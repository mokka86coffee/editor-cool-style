'use strict';
// ---- the smoke and the lightning behind «история строк» (the owner's mockup, «фокус») ---- the threads of line-weave.js lit by one shader over the whole window: teal, and warm around the chosen commit, the newest
// at the bottom right, the oldest far at the top left; the smoke is dimmer under the two windows of code. It moves all the time the window is open, the scene sleeps under it. Closed, or in a hidden tab: no frame, no timer.
// lhSmoke.open(host, state): the canvases #lhGl and #lhBolt come under everything in host; go(state): another commit or other places of the windows; size(): the window has another size; close(): the last picture stays,
// host fades it. state = { i, n, boxes }: the commit (0 is the newest), how many there are, «было» and «стало» [x0, y0, x1, y1, x0, y0, x1, y1] in pixels.
// Kept light: the weaving goes on in a worker, once for a size, and to the card at most 3 times (no worker: 8 ms of a frame, to the card every 250 ms); the lightning is drawn for the 620 ms it grows, then only the opacity
// of its canvas trembles; slow frames make the canvas of the smoke smaller. The threads stay on the card after close() for the next time
var lhSmoke = (() => {                                                        // var: the window asks window.lhSmoke too
  const FS = `precision highp float; varying vec2 u; uniform sampler2D A, B; uniform vec2 R, P, O, AX; uniform float T, V, G, Z; uniform vec4 K1, K2;
float h(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
float ax(vec2 p) { return dot(p - O, AX) / dot(AX, AX); }
float pane(vec2 x, vec4 k) { vec2 a = vec2(k.x - R.x * .012, k.y + R.y * .03), b = vec2(k.x + (k.z - k.x) * .80, k.w - R.y * .02), e = max(max(a - x, x - b), 0.) / vec2(R.x * .085, R.y * .085); return exp(-dot(e, e) * 1.15); }
void main() {
  vec2 x = vec2(u.x, 1. - u.y) * R; float U = R.y / 900.;
  /* emptiness: a little teal light from above and from below */
  vec2 c = (x - vec2(R.x * .50, R.y * .02)) / vec2(R.x * .52, R.y * .70), c2 = (x - vec2(R.x * .62, R.y * 1.08)) / vec2(R.x * .60, R.y * .42);
  vec3 col = mix(vec3(.078, .088, .115), vec3(.078, .088, .115), exp(-dot(c, c) * 1.1)) + vec3(.034, .054, .058) * exp(-dot(c2, c2) * 1.2);
  /* the threads sway, the farther along the way the more */
  float al = ax(x), pl = ax(P); vec2 w = vec2(n(x / (120. * U) + vec2(T * .05, -T * .03)), n(x / (120. * U) + vec2(7. - T * .04, 3. + T * .05))) - .5; w += (vec2(n(x / (44. * U) + T * .07), n(x / (44. * U) + 9. - T * .06)) - .5) * .35;
  vec2 z = (x + w * 26. * U * (.15 + smoothstep(0., 1., al)) - O) / (1. + .10 * Z) + O; float show = (al < 0. ? 1. : smoothstep(0., 1., (G * 1.25 - al) * 6.)) * step(0., z.x) * step(z.x, R.x);
  vec2 a = texture2D(A, z / R).rg * show, b = texture2D(B, z / R).rg * show; float fib = a.r * 1.7, core = a.g * 1.7, bod = (b.r + b.g) * 1.4;
  /* where the charge is: around the chosen commit, and a weaker trace to it */
  vec2 d = (x - P) / (vec2(205., 150.) * U), e = (x - P) / (vec2(420., 300.) * U); float hot = exp(-dot(d, d) * 1.25), heat = V * (hot + exp(-dot(e, e) * 1.6) * .22 + smoothstep(pl + .04, pl - .09, al) * .34 + exp(-max(0., al) * 6.) * .16);
  col *= 1. - smoothstep(.0, .55, bod) * .30;
  vec3 teal = vec3(.36, .62, .66) * (pow(fib, 1.12) * 1.25 + bod * .20 + core * .16) + vec3(.62, .84, .86) * pow(max(0., fib - .34), 1.5) * 1.35; teal *= mix(.60, 1.12, smoothstep(0., .7, al)) * (1. - min(.72, heat * .8)) * .62;
  float f = core * 1.25 + fib * .55; vec3 warm = vec3(.60, .235, .085) * (bod * .62 + f * .75) + vec3(1., .54, .27) * pow(f, 1.55) * 1.45 + vec3(1., .86, .68) * pow(max(0., f - .42), 1.7) * 2.6; warm = warm / (1. + warm * .42);
  col += (teal + warm * heat * .92 + vec3(.30, .125, .05) * hot * V * .16) * .92 * (1. - .74 * max(pane(x, K1), pane(x, K2)));
  col *= 1. - .17 * pow(length((u - .5) * vec2(1.05, .9)) * 1.25, 3.); col += (h(x + fract(T)) - .5) / 190.; gl_FragColor = vec4(pow(1. - exp(-col * 1.16), vec3(.96)), 1.);
}`;
  const VS = 'attribute vec2 a; varying vec2 u; void main() { u = a * .5 + .5; gl_Position = vec4(a, 0, 1); }', dpr = () => devicePixelRatio || 1, cl = (a, b, x) => Math.max(a, Math.min(b, x));
  let on = false, raf = 0, late = 0, W = 0, H = 0, C = null, S = { i: 0, n: 1, boxes: [] };                 // C: lineCourse of this size
  let cGl = null, cBolt = null, g = null, card = null;                                                      // card: the program and the textures; null while the context is lost
  let made = '', job = null, rest = null, front = 0;                                                                     // made: the size whose threads are whole on the card; job: the weaving under way; front: how far they are woven
  let at = 0, back = 0, grow = 0, lit = 0, bolt = [], age = 0, drawn = -1, last = 0, redo = false;          // at: the warm place on the way; back: the commit as the picture follows it; age, drawn: of the lightning
  let dead = false;                                                           // the shader did not link: a plain ground, no frames
  let top = 1.5, was = 0, since = 0, sum = 0, count = 0, slow = 0;                                          // the measure of the frames; top: the most dots to a pixel, only goes down
  const spot = () => S.n > 1 ? .07 + S.i / (S.n - 1) * .82 : .22, ask = () => { if (on && !dead && !raf && !document.hidden) raf = requestAnimationFrame(frame); };

  // ---- the card. The program is not asked for its state before it is ready: asking makes the page wait for the compiler
  function setup() {
    const sh = (t, s) => { const o = g.createShader(t); g.shaderSource(o, s); g.compileShader(o); g.attachShader(p, o); }, p = g.createProgram(); sh(g.VERTEX_SHADER, VS); sh(g.FRAGMENT_SHADER, FS); g.bindAttribLocation(p, 0, 'a'); g.linkProgram(p);
    g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0);
    for (const k of [0, 1]) {
      g.activeTexture(g.TEXTURE0 + k); g.bindTexture(g.TEXTURE_2D, g.createTexture()); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, 1, 1, 0, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4));
      for (const [a, b] of [[g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE], [g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR]]) g.texParameteri(g.TEXTURE_2D, a, b);
    }
    card = { p, max: g.getParameter(g.MAX_TEXTURE_SIZE), u: null, x: g.getExtension('KHR_parallel_shader_compile') };
  }
  function compiled() {
    if (!card || card.u) return true; if (card.x && !g.getProgramParameter(card.p, card.x.COMPLETION_STATUS_KHR)) return false;
    if (!g.getProgramParameter(card.p, g.LINK_STATUS)) { if (!g.isContextLost()) { console.warn('line-smoke:', g.getProgramInfoLog(card.p)); dead = true; cancelAnimationFrame(raf); raf = 0; drop(); dismiss(); cGl.style.display = 'none'; } card = null; return true; }
    g.useProgram(card.p); card.u = {}; for (const k of 'A B R P O AX T V G Z K1 K2'.split(' ')) card.u[k] = g.getUniformLocation(card.p, k); g.uniform1i(card.u.B, 1); return true;
  }
  function send(tex, soft, to) { if (card) [tex, soft].forEach((c, k) => { g.activeTexture(g.TEXTURE0 + k); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, c); }); front = Math.max(front, to); }
  function canvases() {
    const make = id => { const c = document.createElement('canvas'); c.id = id; c.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none'; return c; };
    cGl = make('lhGl'); cBolt = make('lhBolt'); g = cGl.getContext('webgl', { antialias: false, alpha: false, depth: false }); if (!g) return;
    cGl.addEventListener('webglcontextlost', e => { e.preventDefault(); card = null; drop(); made = ''; front = 0; });
    cGl.addEventListener('webglcontextrestored', () => { setup(); if (on) { weave(); ask(); } }); if (!g.isContextLost()) setup();
  }

  // ---- the weaving. The old threads, stretched, stay till the new ones are whole
  // the end of a worker holds the page for ~100 ms while the card draws: the one that has done its work stays idle till the window is closed
  function dismiss() { if (rest) rest.terminate(); rest = null; }
  function drop() { if (job && job.w) { job.w.terminate(); URL.revokeObjectURL(job.url); } job = null; }
  function weave() {
    if (!card) return; const q = Math.min(1.6, dpr(), card.max / W, card.max / H), key = [W, H, q].join(); if (made === key) return drop(); if (job && job.key === key) return; drop(); dismiss(); const j = job = { key, w: null, url: '', loom: null, sent: 0 }, whole = made !== '';
    const hand = () => { if (j.w) { j.w.terminate(); URL.revokeObjectURL(j.url); j.w = null; } j.c = document.createElement('canvas'); j.loom = lineLoom(j.c, W, H, q); j.small = document.createElement('canvas'); j.whole = whole; };
    if (typeof OffscreenCanvas === 'undefined') return hand();
    try { j.url = URL.createObjectURL(new Blob([[lineCourse, lineLoom, lineWeaveWorker].join('\n'), '\nlineWeaveWorker()'], { type: 'text/javascript' })); j.w = new Worker(j.url); } catch (e) { URL.revokeObjectURL(j.url); return hand(); }
    const fall = () => { if (job === j) { hand(); ask(); } }; j.w.onerror = e => { e.preventDefault(); fall(); };
    j.w.onmessage = ({ data }) => { if (job !== j) return; if (data.error) { console.warn('line-weave:', data.error); return fall(); } send(data.tex, data.soft, data.front); data.tex.close(); if (data.front > 1) { URL.revokeObjectURL(j.url); job = null; made = key; rest = j.w; if (!on) dismiss(); } ask(); };
    j.w.postMessage({ W, H, q, whole });
  }
  function byHand(now) {
    const j = job, L = j.loom, t = performance.now(); while (L.left() && performance.now() - t < 8) L.one(); if (L.left() && (j.whole || now - j.sent < 250)) return;
    j.sent = now; send(j.c, L.body(j.small), L.front()); if (!L.left()) { made = j.key; job = null; }
  }

  // ---- the lightning: a trunk along the way and branches at the chosen place
  function charge() {
    const { P, path, tang, wide, hash } = C, t = spot(), c = path(t), sd = S.i * 31 + 5, trunk = []; bolt = []; age = 0; drawn = -1;
    const jag = (a, b, r, sd) => {
      let L = [a, b], q = 0; const len = Math.hypot(b[0] - a[0], b[1] - a[1]); let am = len * r;
      while (len / L.length > 5 && L.length < 260) { const N = [L[0]]; for (let k = 0; k < L.length - 1; k++) { const [x, y] = L[k], [z, w] = L[k + 1], l = Math.hypot(z - x, w - y) || 1, o = (hash(k + q * 97, sd) - .5) * am; N.push([(x + z) / 2 - (w - y) / l * o, (y + w) / 2 + (z - x) / l * o], L[k + 1]); } L = N; am *= .56; q++; }
      return L;
    };
    const m = Math.max(2, Math.ceil(t * 7)); let a = path(.015);
    for (let k = 1; k <= m; k++) { const s = t * k / m, T = tang(s), p = path(s), o = k === m ? 0 : (hash(k, sd) - .5) * 2 * wide(s) * .55, b = [p[0] - T[1] * o, p[1] + T[0] * o]; trunk.push(...jag(a, b, .2, sd + k)); a = b; }
    bolt.push({ L: trunk, w: 1.25, a: .62, from: P[0] });
    const branch = (o, ang, len, w, dep, z) => {
      const L = jag(o, [o[0] + Math.cos(ang) * len, o[1] + Math.sin(ang) * len], .19, z); bolt.push({ L, w, a: .95 - dep * .2 }); if (dep >= 3) return;
      for (let k = 0; k < (dep ? 2 : 3); k++) branch(L[L.length * (.25 + hash(k, z + 3) * .6) | 0], ang + (hash(k, z + 7) - .5) * 1.9, len * (.34 + hash(k, z + 9) * .3), w * .62, dep + 1, z * 3 + k + 11);
    };
    const T = tang(t), A = Math.atan2(T[1], T[0]); [[.05, 190], [.42, 120], [-.38, 130], [Math.PI + .2, 90]].forEach(([d, l], k) => branch(c, A + d + (hash(k, sd + 50) - .5) * .35, l * H / 900 * (.5 + .6 * t), 1.1, 1, sd * 7 + k * 13));
  }
  function strike(k) {                                                        // k: how much of it has grown; the same k is on the canvas already
    if (k === drawn) return; drawn = k; const b = cBolt.getContext('2d'), q = cBolt.width / W; b.setTransform(q, 0, 0, q, 0, 0); b.clearRect(0, 0, W, H); if (!k) return; b.globalCompositeOperation = 'lighter'; b.lineJoin = b.lineCap = 'round';
    for (const B of bolt) {
      const part = cl(0, 1, B.from ? k * 2 : k * 2 - 1), m = Math.max(2, B.L.length * part | 0), end = B.L[B.L.length - 1]; if (!part) continue;
      b.beginPath(); for (let i = 0; i < m; i++) b.lineTo(B.L[i][0], B.L[i][1]);
      for (const [w, o, col] of [[11, .035, '255,120,50'], [4.2, .13, '255,140,70'], [1.7, .5, '255,186,120'], [.7, 1, '255,240,220']]) {
        const v = o * B.a * .37; let ink = `rgba(${col},${v})`; if (B.from) { ink = b.createLinearGradient(B.from[0], B.from[1], end[0] + 1, end[1]); ink.addColorStop(0, `rgba(${col},${v * .12})`); ink.addColorStop(1, `rgba(${col},${v})`); }
        b.strokeStyle = ink; b.lineWidth = w * B.w * H / 900; b.stroke();
      }
    }
    b.globalCompositeOperation = 'source-over';
  }

  // ---- the frames
  const fresh = () => { last = was = sum = count = slow = 0; };
  const fit = () => { const q = Math.min(top, dpr()), w = Math.round(W * q), h = Math.round(H * q); if (cGl.width !== w || cGl.height !== h) { cGl.width = w; cGl.height = h; redo = true; } };
  function measure() { W = innerWidth; H = innerHeight; C = lineCourse(W, H); const q = Math.min(2, dpr()), w = Math.round(W * q), h = Math.round(H * q); fit(); if (cBolt.width !== w || cBolt.height !== h) { cBolt.width = w; cBolt.height = h; } }
  function pace(now) {                                                        // the gap between the calls: 30 of them longer than 22 ms, twice running, and the canvas is made smaller
    const gap = was ? now - was : 0; was = now; since = since || now; if (!gap || job || now - since < 1000) { sum = count = slow = 0; return; }
    sum += gap; if (++count < 30) return; slow = sum / 30 > 22 ? slow + 1 : 0; sum = count = 0; if (slow < 2) return; slow = 0; const q = [1, .75].find(v => v < Math.min(top, dpr()) - .01); if (q) { top = q; fit(); }
  }
  function frame(now) {
    raf = 0; if (!on || document.hidden) return;
    if (still) { const wait = !compiled(); if (job && job.loom) byHand(now); if (wait || job && job.loom) return ask(); return draw(now, 1e5); }
    ask(); pace(now); if (now - last < 24 && !redo) return; const dt = last ? now - last : 0; last = now; if (job && job.loom) byHand(now); draw(now, dt);
  }
  function draw(now, dt) {
    redo = false; at += (spot() - at) * (1 - Math.exp(-dt / 170)); back += (S.i - back) * (1 - Math.exp(-dt / 190)); if (Math.abs(S.i - back) < .001) back = S.i; lit += dt; age += dt;
    const to = front > 1 ? 1.2 : front / 1.25, t = still ? 0 : now / 1000; if (grow < to) grow = Math.min(to, grow + dt / 1500);   // the smoke comes from its beginning, no farther than it is woven
    if (compiled() && card) {
      const u = card.u, p = C.path(at), O = C.P[0], E = C.P[3]; g.viewport(0, 0, cGl.width, cGl.height); g.uniform2f(u.R, W, H); g.uniform2f(u.P, p[0], p[1]); g.uniform2f(u.O, O[0], O[1]); g.uniform2f(u.AX, E[0] - O[0], E[1] - O[1]);
      g.uniform1f(u.T, t % 4000); g.uniform1f(u.G, grow); g.uniform1f(u.Z, S.n > 1 ? back / (S.n - 1) : 0); g.uniform1f(u.V, cl(0, 1, lit / 700) * (.94 + Math.sin(t / 1.3) * .06)); g.uniform4fv(u.K1, S.boxes.slice(0, 4)); g.uniform4fv(u.K2, S.boxes.slice(4, 8)); g.drawArrays(g.TRIANGLES, 0, 3);
    }
    strike(cl(0, 1, age / 620)); cBolt.style.opacity = ((.34 + Math.sin(t / 1.7) * .03) / .37).toFixed(3);
  }
  const seen = () => { cancelAnimationFrame(raf); raf = 0; fresh(); ask(); };

  function open(host, state) {
    if (!cGl) canvases(); if (cGl.parentNode !== host) host.prepend(cGl, cBolt); S = { ...state }; if (!on) document.addEventListener('visibilitychange', seen); on = true;
    clearTimeout(late); measure(); at = spot(); back = S.i; grow = lit = since = 0; charge(); age = -350; fresh(); redo = true; weave(); ask(); if (!still) cGl.animate([{ opacity: 0 }, { opacity: 1 }], 500);
  }
  function go(state) { if (!on) return; const other = state.i !== S.i || state.n !== S.n; S = { ...state }; if (other) charge(); ask(); }
  function size() { if (!on) return; clearTimeout(late); late = setTimeout(() => { measure(); charge(); weave(); redo = true; ask(); }, 160); }
  function close() { on = false; cancelAnimationFrame(raf); raf = 0; clearTimeout(late); document.removeEventListener('visibilitychange', seen); dismiss(); }
  return { open, go, close, size };
})();
