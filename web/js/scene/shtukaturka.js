'use strict';
// ---- «штукатурка»: the fourth light theme. A breach in a plastered wall, a town with domes in it and a lamp in the open top of the tower, whose light turns over the stones; a save makes the lamp
// flare up and crumbs fall from the wall, in 8 seconds all is back ----
// Loaded before scenes.js, after light.js (its colours), origami.js (the haze, ogEase) and zakat.js (the rectangle of a picture, ownProg, ownTex). The wall with its light, shadow and cracks and the light
// of the lamp are pictures (pics.js): till they come, or if they do not, there is only the paper. Lengths are in R = SH_R radii of the ring, as in the mock-up, y down
const SH_BG = 'vec3(.8627,.8549,.8314)', SH_R = .85, SH_PIC = [-3.1, -2.55, 6.2, 4.5];   // SH_PIC: where the breach and its light lie: left, top, width, height
// The code and the terminal lie over dark stones: there the wall and the light go over to the paper, in the shaders, so it costs nothing when the text is scrolled. ed, tm: the boxes of the two in css px of the
// window, left, top, right, bottom (shBoxes); the edges are long and smooth, below the haze goes out with the code (the mask of .ed-body, code.css); on the plain wall it is not seen
const SH_HAZE = 'uniform vec4 ed, tm; ' + hazeOf(SH_BG).replace('haze(', 'haze0(') + ` float over(vec2 p, vec4 b, vec2 x, vec2 y){ return smoothstep(b.x-100.,b.x+10.,p.x)*(1.-smoothstep(b.z+x.x,b.z+x.y,p.x))*(1.-smoothstep(b.w+y.x,b.w+y.y,p.y)); }
vec3 haze(vec3 c, vec2 u){ vec2 p=u*win; return mix(${SH_BG},haze0(c,u),(1.-.95*over(p,ed,vec2(-60.,90.),vec2(-.15*(ed.w-ed.y),50.)))*(1.-.86*over(p,tm,vec2(0.,110.),vec2(-10.,130.)))); }`;
// the wall does not move: one picture in the size of the window (glGround, scenes.js), drawn once after a layout and when the box of the code or of the terminal changes
const SHTUKATURKA_FS = 'uniform sampler2D G; uniform vec2 win; ' + SH_HAZE + ' void main(){ vec2 u=vec2(gl_FragCoord.x/R.x,1.-gl_FragCoord.y/R.y); gl_FragColor=vec4(haze(texture2D(G,u).rgb,u),1.); }';
let shEd = [-1e4, 0, -1e4, 0], shTm = shEd, shRO = null;
function shBoxes() {                                                         // from the observer only, after a layout of the page: it does not make one. A box that ends above the breach has no haze
  const at = e => { const r = e.getBoundingClientRect(); return r.width && !edFull && r.bottom + 130 > by + SH_PIC[1] * RAD * SH_R ? [r.left, r.top, r.right, r.bottom] : [-1e4, 0, -1e4, 0]; }, a = at($('ed')), b = at($('term'));
  if (a.join() + b.join() === shEd.join() + shTm.join()) return; shEd = a; shTm = b; glDirty = true; if (still) drawFrame(performance.now());
}
function shPre() { const u = k => gl.getUniformLocation(prog, k); gl.uniform2f(u('win'), W, H); gl.uniform4f(u('ed'), ...shEd); gl.uniform4f(u('tm'), ...shTm); }
function shGround(g) {                                                       // g in css px of the window
  const im = picsGot, R = RAD * SH_R; g.fillStyle = LIGHTS.shtukaturka.css.paper; g.fillRect(0, 0, W, H); if (!im) return;
  const x = bx - 10 * R, y = by - 6.2 * R, w = 19.5 * R, h = 8.5 * R;
  for (let i = Math.floor(-x / w); x + i * w < W; i++) for (let j = Math.floor(-y / h); y + j * h < H; j++) {   // a wide or a tall window is larger than the plaster: it goes on as in a mirror, without a seam
    g.save(); g.translate(x + (i + (i & 1)) * w, y + (j + (j & 1)) * h); g.scale(i & 1 ? -1 : 1, j & 1 ? -1 : 1); g.drawImage(im.ground, 0, 0, w, h); g.restore();
  }
  g.drawImage(im.wall, bx + SH_PIC[0] * R, by + SH_PIC[1] * R, SH_PIC[2] * R, SH_PIC[3] * R);
}

// The light: the picture of all the lamp can light, times two turning rays (rot, the angle). The three layers of the mock-up (soft-light, overlay, plain) lie on an empty canvas, so they come to one formula
const SH_LAMP = headOf(SH_HAZE) + `uniform sampler2D s; uniform vec4 q; uniform float g, rot;
void main(){ vec2 u=(P-q.xy)/q.zw; vec4 m=texture2D(s,u); if(m.a<=0.){ gl_FragColor=vec4(0.); return; }
  vec2 v=(u-vec2(3.13/6.2,2.055/4.5))*vec2(6.2,4.5); float h=fract((atan(v.y,v.x)-rot)/3.14159265)*.5, lo=.22+g*.5, k=h<.075? mix(1.,lo,h/.075):h<.425? lo:mix(lo,1.,(h-.425)/.075);
  vec3 c=m.rgb/m.a, o=mix(2.*c*c,1.-2.*(1.-c)*(1.-c),step(.5,c)); float A=m.a*k, a=.95*A, b=(.30+g*.5)*A, e=(.10+g*.16)*A;
  vec4 r=vec4(b*(1.-a)*c+b*a*o+(1.-b)*c*a,b+a*(1.-b)); gl_FragColor=veiled(vec4(c*e,e)+r*(1.-e)); }`;
const SH_FIRE = headOf(SH_HAZE) + `void main(){ float d=distance(P,at.xy)/at.z; vec4 a=vec4(1.,.969,.871,.98), b=vec4(1.,.831,.549,.72), e=vec4(1.,.667,.353,0.), c=d<.22? mix(a,b,d/.22):mix(b,e,min(1.,(d-.22)/.78)); gl_FragColor=veiled(vec4(c.rgb*c.a,c.a)); }`;
function shSetup(g) {
  g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), g.STATIC_DRAW);
  g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  return { lamp: ownProg(g, ZK_VS, SH_LAMP), fire: ownProg(g, ZK_VS, SH_FIRE), tex: null, key: '' };
}
// the glow, sv seconds after a save: from what there was at the moment of the save (shAt), so a second one does not put the lamp out
let shAt = 0;
const shGlow = sv => sv < 0 ? 0 : (shAt + (1 - shAt) * ogEase(0, .5, sv)) * (1 - ogEase(2.5, 8, sv));
// the crumbs, y up from the centre: now and then one, a handful after a save
const shCrumbs = [];
function shFall(g, dt, sv) {
  const R = RAD * SH_R, r = Math.random;
  for (let n = Math.floor(dt * (sv >= 0 && sv < 1.2 ? 30 : .7) + r()); n > 0 && shCrumbs.length < 160; n--) { const u = r() * 6.28; shCrumbs.push({ x: Math.cos(u) * 1.25, y: Math.sin(u) * 1.02, vx: (r() - .5) * .10, vy: -r() * .12, s: .006 + r() ** 3 * .034, c: 188 + r() * 50 | 0, a: r() * 6, va: (r() - .5) * 5 }); }
  for (let i = shCrumbs.length - 1; i >= 0; i--) {
    const p = shCrumbs[i]; p.vy -= dt * 1.5; p.x += p.vx * dt; p.y += p.vy * dt; p.a += p.va * dt; if (p.y < -1.8) { shCrumbs.splice(i, 1); continue; }
    const x = bx + p.x * R, y = by - p.y * R, s = p.s * R, n = Math.cos(p.a) * s, m = Math.sin(p.a) * s, at = (u, v) => [x + u * n - v * m, y + u * m + v * n];
    g.fillStyle = 'rgba(50,44,40,.22)'; g.beginPath(); g.arc(x + s * .7, y + s * .9, s * .6, 0, 7); g.fill();
    g.fillStyle = `rgb(${p.c},${p.c - 4},${p.c - 12})`; g.beginPath(); g.moveTo(...at(-.6, -.3)); g.lineTo(...at(.2, -.6)); g.lineTo(...at(.6, .1)); g.lineTo(...at(-.1, .5)); g.fill();
  }
}
function shDraw(out, t, dt, sv) {
  if (!shRO && window.ResizeObserver) { shRO = new ResizeObserver(shBoxes); shRO.observe($('ed')); shRO.observe($('term')); }
  const im = picsGot; if (!im) return;
  const o = ownGlFor({ antialias: false, depth: false, premultipliedAlpha: true }, shSetup); if (!o) return; const { c, g, u } = o, [x, y, w, h] = ownBox, k = c.width / w, R = RAD * SH_R, ga = shGlow(sv), key = c.width + ' ' + c.height + ' ' + RAD;
  if (u.key !== key) { u.key = key; u.tex = ownTex(g, u.tex, im.lamp, Math.min(im.lamp.width, Math.round(SH_PIC[2] * R * k))); }
  g.viewport(0, 0, c.width, c.height); g.clear(g.COLOR_BUFFER_BIT);
  const put = (s, at, q) => { g.useProgram(s.p); g.uniform4f(s.box, x, y, w, h); g.uniform2f(s.win, W, H); g.uniform3f(s.at, ...at); g.uniform4f(s.q, ...q); g.uniform4f(s.ed, ...shEd); g.uniform4f(s.tm, ...shTm); g.uniform1f(s.g, ga); g.uniform1f(s.rot, t * .3 % 6.283185307179586); g.drawArrays(g.TRIANGLE_STRIP, 0, 4); };
  const X = bx + .03 * R, Y = by - .485 * R; put(u.lamp, [bx, by, R], [bx + SH_PIC[0] * R, by + SH_PIC[1] * R, SH_PIC[2] * R, SH_PIC[3] * R]); put(u.fire, [X, Y, R * (.15 + ga * .14)], [X - R * .4, Y - R * .4, R * .8, R * .8]);
  out.drawImage(c, x, y, w, h); if (!still) shFall(out, dt, sv);
}
const SHTUKATURKA = { fs: SHTUKATURKA_FS, own: 1, realT: 1, flat: 1, sharp: 1, gov: false, pics: 'shtukaturka', ground: shGround, pre: shPre, light: LIGHTS.shtukaturka, disc: 'rgba(220,218,212,.88)', rdIn: 1.12, rdCol: '#ffb04a', lamps: { M: '#e8860c', A: '#0fa35a', D: '#d81e3c' }, tagX: 1.82, bare: [-1.72, -1.6, 1.9], box: [2.64, 2.17, 2.64, 1.66], px: 2.2e6, draw: shDraw, saved(sv) { shAt = shGlow(sv); }, drop() { shCrumbs.length = 0; if (shRO) { shRO.disconnect(); shRO = null; } } };
