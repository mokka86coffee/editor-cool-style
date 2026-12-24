'use strict';
// ---- «кольцо»: a ring of light in the place of the beacon's: threads wound along it, plumes that break away, whirls that ride on it, still water below; a save sends one bright pulse round it ----
// Loaded before scenes.js, which takes RING into SCENES. Everything that moves is on the object's canvas (own.js) and is computed from the time, nothing piles up.
// The cost: about 1750 pieces of thread in a frame, each with its own light and width. They are sorted into bins of the same look, and a bin is one path and one stroke.
// The background does not move: a shader drawn only when the scene is laid out anew (flat). d: the pixel from the ring's centre, in the heights of the sample, y down
const RING_FS = `void main(){ float k=.19/Q; vec2 g=gl_FragCoord.xy, d=(g-B*R)/R.y*k; d.y=-d.y-.085;
  // a radial gradient whose focus lies .08 below its centre: 0 at the focus, 1 on the circle of .75
  float a=.75*.75-.08*.08, b=-.08*d.y, s=(-b+sqrt(b*b+a*dot(d,d)))/a;
  vec4 c=s<.45? mix(vec4(92.,95.,102.,.55),vec4(50.,52.,57.,.45),s/.45):mix(vec4(50.,52.,57.,.45),vec4(16.,17.,19.,0.),min(1.,(s-.45)/.55));
  vec3 o=mix(vec3(16.,17.,19.),c.rgb,c.a)+h2(g)-.5;
  // the dark under the code, the menu and the bottom line, in the colour of the background; on the object's canvas it is rgDim
  vec2 uv=g/R; float y=1.-uv.y;
  float l=uv.x<.28? mix(.84,.72,uv.x/.28):.72*(1.-min(1.,(uv.x-.28)/.19)), t=y<.34? mix(.82,.74,y/.34):.74*(1.-min(1.,(y-.34)/.22)), e=.8*(1.-min(1.,uv.y/.10));
  gl_FragColor=vec4(mix(vec3(14.,15.,17.),o,(1.-l)*(1.-t)*(1.-e))/255.,1.); }`;

const rgTAU = Math.PI * 2, rgMix = (a, b, t) => a + (b - a) * t, rgClamp = x => Math.min(1, Math.max(0, x)), rgSmooth = (a, b, x) => { x = rgClamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const rgRng = s => () => (s = Math.imul(s ^ s >>> 15, 1 | s), s = s + Math.imul(s ^ s >>> 7, 61 | s) ^ s, ((s ^ s >>> 14) >>> 0) / 4294967296);
const rgH = i => { const v = Math.sin(i * 91.7) * 43758.5; return v - Math.floor(v); };
let rg = null;                                                               // the threads, the noise, the gradients: made in the first frame after a layout, let go by drop()
function rgMake(g) {
  const r = rgRng(21), q = rgRng(3), N = new Float32Array(65536), RT = [], PL = [], ST = [], WH = [], X = bx, Y = by, R = RAD;
  for (let i = 0; i < 65536; i++) N[i] = q();
  for (let i = 0; i < 250; i++) { const deep = r(); RT.push({ a: r() * 6.283, len: .5 + r() * 1.7, ro: deep < .7 ? .80 + r() * .20 : .45 + r() * .4, am: deep < .7 ? .03 + r() * .06 : .06 + r() * .13, f: 1.2 + r() * 3.4, w: .10 + r() * .16, p: r() * 60, al: deep < .7 ? .20 + r() * .42 : .08 + r() * .2, lw: r() < .12 ? 1.7 : .7, tw: 2 + r() * 5 }); }
  for (let i = 0; i < 120; i++) { const k = i % 3; PL.push({ k, a: [-.35, 2.25, .75][k] + (r() - .5) * .5, len: [1.0, .95, .8][k] * (.55 + r() * .6), out: [.42, .55, .40][k] * (.75 + r() * .4), p: r() * 40, am: .02 + r() * .055, al: .10 + r() * .34, lw: r() < .1 ? 1.6 : .7, sp: .05 + r() * .06, ph: r() }); }
  for (let i = 0; i < 74; i++) ST.push({ y: Math.pow(r(), 1.5), x: r() - .5, l: .08 + Math.pow(r(), 2) * .7, al: .15 + r() * .6, p: r() * 6.28 });
  for (let j = 0; j < 6; j++) for (let i = 0; i < 11; i++) WH.push({ i, j, q: .7 + .5 * rgH(i + j * 13), al: .16 + .3 * rgH(i * 3 + j), sp: .55 + .2 * rgH(j), size: .17 + .09 * rgH(j + 3) });
  const rad = (x, y, r1, stops) => { const o = g.createRadialGradient(x, y, 0, x, y, r1); for (const [p, c] of stops) o.addColorStop(p, c); return o; };
  const lin = (x0, y0, x1, y1, stops) => { const o = g.createLinearGradient(x0, y0, x1, y1); for (const [p, a] of stops) o.addColorStop(p, `rgba(0,0,0,${a})`); return o; };
  // the water lies .23 of the height below the centre in the sample; where the window ends sooner it comes nearer to the ring
  const y0 = Y + R * Math.min(1.21, Math.max(1.08, (H - 3 - Y) / R - .35));
  rg = { N, RT, PL, ST, WH, y0, yh: Math.max(0, Math.min(R * .4316, H - 3 - y0)),
    glow: rad(X, Y + R * .82, R * 1.05, [[0, 'rgba(240,244,255,.34)'], [.35, 'rgba(190,200,220,.10)'], [1, 'rgba(180,190,210,0)']]),
    glowK: rad(X, Y + R * .82, R * 1.05, [[0, 'rgba(240,244,255,.25)'], [.35, 'rgba(240,244,255,0)']]),      // what a save adds to it
    water: rad(X, 0, R * 1.5, [[0, 'rgba(235,240,252,.66)'], [1, 'rgba(200,210,230,0)']]),
    streak: (o => { o.addColorStop(0, 'rgba(225,232,246,0)'); o.addColorStop(.5, 'rgb(235,240,252)'); o.addColorStop(1, 'rgba(225,232,246,0)'); return o; })(g.createLinearGradient(0, 0, 1, 0)),   // a line of light on the water, one unit long: stretched to its length
    dimL: lin(0, 0, W * .47, 0, [[0, .84], [.28 / .47, .72], [1, 0]]), dimT: lin(0, 0, 0, H * .56, [[0, .82], [.34 / .56, .74], [1, 0]]), dimB: lin(0, H, 0, y0 - H * .015, [[0, .8], [1, 0]]), dimR: lin(X + R * 2.4, 0, X + R * 1.9, 0, [[0, 1], [1, 0]]) };   // dimR: the water fades out before the edge of the box; the dark at the bottom begins where the water does, as in the sample
}
function rgNs(x, y) {
  const T = rg.N, i = Math.floor(x), j = Math.floor(y); let u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
  const i0 = i & 255, i1 = i + 1 & 255, j0 = (j & 255) << 8, j1 = (j + 1 & 255) << 8, a = T[i0 + j0], c = T[i0 + j1], p = a + (T[i1 + j0] - a) * u;
  return p + (c + (T[i1 + j1] - c) * u - p) * v;
}
// the bins: light in 12 steps (even in ratio, so the faint ones are as true as the bright), three widths, four tints
const rgA = 12, rgLo = Math.log(.012), rgBins = new Map(), rgPt = new Float64Array(64), rgC = [.35, .85, 1, .5], rgL = [.6, 1, 1.15, .8];
function rgBin(al, lw, k) {
  const a = Math.min(rgA - 1, Math.max(0, Math.round((Math.log(Math.max(.004, al)) / rgLo) * (rgA - 1)))), w = lw < .62 ? 0 : lw < 1.05 ? 1 : 2, c = Math.round(k * 3), key = a * 12 + w * 4 + c;
  let b = rgBins.get(key); if (!b) rgBins.set(key, b = { p: new Path2D(), a: Math.exp(a / (rgA - 1) * rgLo), w: [.45, .78, 1.7][w], c: `rgb(${rgMix(214, 255, c / 3) | 0},${rgMix(222, 251, c / 3) | 0},${rgMix(236, 246, c / 3) | 0})` });
  return b.p;
}
// a thread of n steps (its points are in rgPt) in four pieces: thin and faint at the ends
function rgLine(n, al, lw, k) {
  for (let c = 0; c < 4; c++) {
    const o = al * rgC[c]; if (o < .004) continue;                           // less than one step of the screen's brightness
    const p = rgBin(Math.min(1, o), lw * rgL[c], k), from = c * n >> 2, to = (c + 1) * n >> 2;
    p.moveTo(rgPt[from * 2], rgPt[from * 2 + 1]); for (let i = from + 1; i <= to; i++) p.lineTo(rgPt[i * 2], rgPt[i * 2 + 1]);
  }
}
function rgDraw(g, t, dt, sv) {
  if (!rg) rgMake(g);
  const X = bx, Y = by, R = RAD, on = sv >= 0 && sv < 7, kick = on ? rgSmooth(0, .5, sv) * (1 - rgSmooth(1.5, 6.5, sv)) : 0, head = Math.PI / 2 + sv * 2.6, sin = Math.sin, cos = Math.cos, P = rgPt;
  g.save(); g.globalCompositeOperation = 'lighter';
  g.fillStyle = rg.glow; g.fillRect(X - R * 1.3, Y - R * .5, R * 2.6, R * 2.6);
  if (kick > 0) { g.globalAlpha = kick; g.fillStyle = rg.glowK; g.fillRect(X - R * .4, Y + R * .4, R * .8, R * .8); g.globalAlpha = 1; }
  // the glass of the ring
  g.lineCap = 'round';
  for (const [k, a, w] of [[1.02, .55, 1.3], [.985, .16, 5], [.80, .34, 1], [.765, .14, 3]]) { g.lineWidth = w; g.strokeStyle = `rgba(214,222,236,${a * .5})`; g.beginPath(); g.arc(X, Y, R * k, 0, rgTAU); g.stroke(); }
  for (const [k, a0, l, w, al] of [[.90, -2.35, .55, 3.4, .55], [.93, -1.75, .22, 2.2, .7], [.80, 2.55, .9, 2.4, .6], [1.02, .35, 1.6, 2.2, .75], [.775, -.5, .7, 1.4, .4]]) {
    const a = a0 + sin(t * .13 + k * 9) * .14; g.strokeStyle = `rgba(245,248,255,${al * .26})`;
    for (let i = 0; i < 5; i++) { g.lineWidth = w * (1 - i * .15); g.beginPath(); g.arc(X, Y, R * k, a + i * l * .09, a + l - i * l * .09); g.stroke(); }
  }
  // the threads
  for (const s of rg.RT) {
    const a0 = s.a + t * s.w, mid = a0 + s.len / 2, low = .32 + .95 * Math.pow(.5 + .5 * sin(mid), 1.6); let pu = 0;
    if (on) { const d = Math.abs(((mid - head) % rgTAU + rgTAU + Math.PI) % rgTAU - Math.PI); pu = Math.exp(-d * d * 3.5) * Math.exp(-sv * .5) * 1.5; }
    for (let i = 0; i <= 28; i++) {
      const u = i / 28, a = a0 + u * s.len, sw = (rgNs(a * s.f + s.p, t * .16 + s.p) - .5) * 2, r = R * (s.ro + sw * s.am + sin(u * rgTAU * s.tw * .5 + t * .7 + s.p) * .012), b = a + sw * s.am * 1.3;
      P[i * 2] = X + cos(b) * r; P[i * 2 + 1] = Y + sin(b) * r;
    }
    rgLine(28, s.al * (low + pu), s.lw * (1 + pu * .5), rgClamp(low * .6 + pu));
  }
  // plumes: they leave the ring along the turn, curl and thin out
  for (const s of rg.PL) {
    const run = (t * s.sp + s.ph) % 1, br = sin(Math.PI * run), A = s.a + sin(t * .07 + s.k) * .10, dir = s.k === 1 ? 1 : -1; if (br < .04) continue;
    for (let i = 0; i <= 24; i++) {
      const v = i / 24 * s.len * (.55 + .45 * run + kick * .18), sw = rgNs(v * 3.2 + s.p, t * .2 + s.p) - .5, a = A + dir * v * (1 - v * .28) + sw * s.am * 6 * v, r = R * (.94 + s.out * v * v * (1 + kick * .2) + sw * .34 * v);
      P[i * 2] = X + cos(a) * r; P[i * 2 + 1] = Y + sin(a) * r;
    }
    rgLine(24, s.al * br * (1 + kick), s.lw, .4 + kick * .5);
  }
  // whirls: small spirals that ride along the ring and spin as they go
  for (const s of rg.WH) {
    const j = s.j, br = .55 + .45 * sin(t * .21 + j * 1.9), va = j * 1.047 + t * .13 + sin(t * .09 + j) * .2, vr = R * (.86 + .10 * sin(j * 2.3 + t * .11)), vx = X + cos(va) * vr, vy = Y + sin(va) * vr, size = R * s.size * (1 + kick * .35), b0 = s.i / 11 * rgTAU + t * s.sp;
    for (let i = 0; i <= 24; i++) {
      const u = i / 24, a = b0 - Math.pow(u, .6) * 4.4, d = size * (.05 + u * s.q) * (1 + (rgNs(u * 3 + s.i, t * .2 + j) - .5) * .35);
      P[i * 2] = vx + cos(a) * d; P[i * 2 + 1] = vy + sin(a) * d * .82;
    }
    rgLine(24, s.al * br * (1 + kick), s.i % 5 ? .7 : 1.3, .5 + kick * .5);
  }
  g.lineCap = 'butt'; for (const b of rgBins.values()) { g.globalAlpha = b.a; g.lineWidth = b.w; g.strokeStyle = b.c; g.stroke(b.p); } rgBins.clear();
  // loose sparks
  g.fillStyle = 'rgb(230,236,248)';
  for (let i = 0; i < 90; i++) { const q = rg.PL[i], a = q.a * 3 + i * 1.7 + t * (.03 + q.sp * .5), r = R * (1.02 + .8 * rgH(i) * (.6 + .4 * sin(t * .1 + i))); g.globalAlpha = .25 + .25 * sin(t * .8 + i * 2.1); g.fillRect(X + cos(a) * r, Y + sin(a) * r, 1.3, 1.3); }
  // still water below, holding the light
  const y0 = rg.y0, w0 = R * 8.42; g.save(); g.translate(0, y0 + 6); g.scale(1, .085); g.globalAlpha = (.36 + kick * .3) / .66; g.fillStyle = rg.water; g.fillRect(X - R * 1.5, -R * 1.5, R * 3, R * 3); g.restore();
  g.fillStyle = rg.streak;
  for (const s of rg.ST) {
    const w = w0 * .62 * s.l, x = X + s.x * w0 * .5 * (.35 + s.y) + sin(t * .12 + s.p) * 9, near = Math.exp(-Math.pow((x - X) / (R * 1.5), 2));
    g.globalAlpha = rgClamp(s.al * (.10 + near * .55) * (.75 + .25 * sin(t * .5 + s.p)) * (1 - s.y * .55) * (1 + kick * .7)); g.save(); g.translate(x - w / 2, y0 + s.y * rg.yh); g.scale(w, 1); g.fillRect(0, 0, 1, 1); g.restore();
  }
  // rgDim: the same dark as in the shader, taken off the light
  g.globalAlpha = 1; g.globalCompositeOperation = 'destination-out';
  g.fillStyle = rg.dimL; g.fillRect(0, 0, W * .47, H); g.fillStyle = rg.dimT; g.fillRect(0, 0, W, H * .56); g.fillStyle = rg.dimB; g.fillRect(0, rg.y0 - H * .015, W, H); g.fillStyle = rg.dimR; g.fillRect(X + R * 1.9, rg.y0, R * .6, H);
  g.restore();
}
// the box: the plumes of a save reach 2.4 RAD to the left and right; nothing is drawn below the water
const RING = { fs: RING_FS, own: 1, realT: 1, flat: 1, gov: false, rdIn: 1.12, rdCol: '#e9eefb', tagX: 1.55, box: [2.4, 2.1, 2.4, 1.7], px: 1e6, draw: rgDraw, drop() { rg = null; } };
