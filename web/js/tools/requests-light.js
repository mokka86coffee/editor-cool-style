'use strict';
// ---- the light of the window of requests (canvas #rqFx under the columns, after the owner's mock-up): the branches of the list, the ring of threads around
// «ОТПРАВИТЬ», the threads from the lines of the body into it and out of it to the lines of the answer ----
// At rest the picture stands and nothing runs: every event asks for one frame (rqLight). Frames follow one another only while a request is on its way and
// 1.6 s after its answer. The listeners are on while the window is open (rqLightOn), closed the canvas has no size. It draws from what is on the screen:
// only the lines in sight, no text. A look that is not lit (RQ.look) has none of it. RQ, rqNow: requests.js
const RQL_BEAD = 2.7;                                                                       // the radius of a bead that runs along a thread on the way
const RQL = { raf: 0, born: -1e4, spin: 0, was: 0, hover: false, quiet: false, cx: $('rqFx').getContext('2d') };   // born: when the last answer came; spin: the turn of the ring; quiet: less motion is asked for
const RQL_ON = [[window, 'resize'], [document, 'selectionchange', () => { if (document.activeElement === $('rqBody')) rqLight(); }], [$('rqBody'), 'focus'], [$('rqBody'), 'blur'], [$('rqCols'), 'scroll'],
  [$('rqGo'), 'mouseenter', () => { RQL.hover = true; rqLight(); }], [$('rqGo'), 'mouseleave', () => { RQL.hover = false; rqLight(); }]];
function rqLight() { if (!RQL.raf && RQ.look.lit && !$('rq').hidden) RQL.raf = requestAnimationFrame(rqFrame); }
function rqLightOn(on) {
  on = on && RQ.look.lit;
  for (const [el, type, f] of RQL_ON) el[on ? 'addEventListener' : 'removeEventListener'](type, f || rqLight, true);
  RQL.hover = false; RQL.born = -1e4; RQL.quiet = on && matchMedia('(prefers-reduced-motion: reduce)').matches; if (on) return rqLight();
  cancelAnimationFrame(RQL.raf); RQL.raf = 0; $('rqFx').width = $('rqFx').height = 0;
}
const rqRand = i => { const q = Math.sin(i * 127.1 + 4.7) * 43758.5; return q - Math.floor(q); }, rqClamp = x => Math.min(1, Math.max(0, x));
function rqRgb(css, name) {                                                                 // a colour of the page as «r,g,b»
  RQL.cx.fillStyle = '#000'; RQL.cx.fillStyle = css.getPropertyValue(name).trim(); const s = RQL.cx.fillStyle;
  return (s[0] === '#' ? [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)) : s.match(/[\d.]+/g).slice(0, 3).map(v => /^color/.test(s) ? Math.round(v * 255) : v)).join();
}
function rqGlow(x, y, rad, c, a) {
  if (a < .01) return; const cx = RQL.cx, g = cx.createRadialGradient(x, y, 0, x, y, rad); g.addColorStop(0, `rgba(${c},${a})`); g.addColorStop(1, `rgba(${c},0)`); cx.fillStyle = g; cx.fillRect(x - rad, y - rad, rad * 2, rad * 2);
}
function rqLine(p, c, w, a0, a1) {                                                          // points, colour, width, from one opacity to another by pieces of four
  const cx = RQL.cx, n = p.length; cx.lineWidth = w;
  for (let i = 0; i + 1 < n; i += 4) { cx.strokeStyle = `rgba(${c},${a0 + (a1 - a0) * i / n})`; cx.beginPath(); cx.moveTo(p[i][0], p[i][1]); for (let k = i + 1; k <= Math.min(n - 1, i + 4); k++) cx.lineTo(p[k][0], p[k][1]); cx.stroke(); }
}
function rqCurve(A, B, C, D, g = 1, n = 28) {                                               // n + 1 points of the first g of a Bezier curve
  const p = []; for (let k = 0; k <= n; k++) { const t = k / n * g, u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t; p.push([a * A[0] + b * B[0] + c * C[0] + d * D[0], a * A[1] + b * B[1] + c * C[1] + d * D[1]]); } return p;
}
// the lines of text in sight in el, whose box is box: { i, y, x0, x1 }. A long text is not split: only the ends of its lines up to the last one in sight are looked for
function rqLines(el, text, box) {
  const css = getComputedStyle(el), lh = parseFloat(css.lineHeight), out = []; RQL.cx.font = `${css.fontSize} ${css.fontFamily}`; const w = RQL.cx.measureText('0').width;
  for (let i = 0, at = 0, end; at <= text.length; i++, at = end + 1) {
    end = text.indexOf('\n', at); if (end < 0) end = text.length; const y = box.y + i * lh - el.scrollTop + lh / 2; if (y > box.y + box.h - 6) break; if (y < box.y + 4) continue;
    const s = text.slice(at, end).trimEnd(), n = s.search(/\S/); if (n >= 0) out.push({ i, y, x0: box.x + n * w - el.scrollLeft, x1: box.x + s.length * w - el.scrollLeft });
  }
  return out;
}
function rqFrame(t) {
  RQL.raf = 0; const cx = RQL.cx, fx = $('rqFx'), O = $('rqCols').getBoundingClientRect(), W = O.width, H = O.height, D = Math.min(2, devicePixelRatio || 1); if (!W) return;
  if (fx.width !== Math.round(W * D) || fx.height !== Math.round(H * D)) { fx.width = Math.round(W * D); fx.height = Math.round(H * D); }
  const css = getComputedStyle($('rq')), TEAL = rqRgb(css, '--teal'), AMB = rqRgb(css, '--amber'), RED = '255,96,80', PALE = '214,228,240';
  cx.setTransform(D, 0, 0, D, 0, 0); cx.clearRect(0, 0, W, H); cx.lineCap = 'round'; cx.globalCompositeOperation = 'lighter';
  const at = el => { const b = el.getBoundingClientRect(); return { x: b.left - O.left, y: b.top - O.top, w: b.width, h: b.height, r: b.right - O.left, cy: b.top - O.top + b.height / 2 }; };
  const q = rqNow(), a = q && q.ans, run = !!RQ.sending && !RQL.quiet, since = RQL.quiet ? 9 : Math.max(0, t - RQL.born) / 1000, fresh = !run && since < 1.6, dt = Math.min(.05, (t - RQL.was) / 1000); RQL.was = t;
  if (run) RQL.spin += dt * 2.6; else if (fresh) RQL.spin += dt * 2.6 * (1 - since / 1.6);
  rqFrameList(at, !!q, TEAL, PALE);
  // the ring: around the button, or over the field when there are no requests
  let X, Y, R; if (q) { const m = at($('rqMid')), g = at($('rqGo')); X = m.x + m.w / 2; Y = g.cy; R = $('rqGo').offsetWidth * .47; } else { const z = at($('rqCurl0')); X = z.x + z.w / 2; Y = z.y - 118; R = 66; }
  rqGlow(X, Y, R * 3.4, AMB, .10); rqGlow(X, Y + R * .72, R * 1.45, AMB, run ? .5 : RQL.hover ? .44 : .32);
  for (let i = 0; i < 130; i++) {
    const from = rqRand(i) * 6.283 + RQL.spin * (.5 + rqRand(i + 9) * .8), len = .7 + rqRand(i + 5) * 1.7, ro = .90 + rqRand(i + 2) * .20, p = [];
    for (let k = 0; k <= 18; k++) { const u = from + len * k / 18, d = R * (ro + .035 * Math.sin(u * 3 + i)); p.push([X + Math.cos(u) * d, Y + Math.sin(u) * d]); }
    rqLine(p, rqRand(i + 4) < .26 ? '255,236,214' : AMB, .85, .04, run || RQL.hover ? .52 : .40);
  }
  if (!q) { const z = at($('rqCurl0')); for (let j = 0; j < 5; j++) rqLine(rqCurve([X + (j - 2) * 5, Y + R + 1], [X + (j - 2) * 9, Y + R + 26], [X + (j - 2) * 34, z.y - 26], [X + (j - 2) * 46, z.y + 4]), AMB, .8, .5, 0); }
  else {
    rqFrameIn(at, X, Y, R, run, t, AMB, PALE);
    if (a && a.down) rqFrameLost(X, Y, R, run, RED); else if (a) rqFrameOut(at, a, X, Y, R, run, fresh, since, a.tone === 'warn' ? AMB : a.tone ? RED : TEAL);
  }
  cx.globalCompositeOperation = 'source-over'; if (run || fresh) rqLight();
}
function rqFrameList(at, some, TEAL, PALE) {                                                // from the name of a site to its requests, from the one shown to its name on the right
  const cx = RQL.cx, view = at($('rqList')); let top = null;
  for (const el of $('rqList').children) { const b = at(el);
    if (el.tagName === 'H2') { top = b; if (b.cy > view.y && b.cy < view.y + view.h) { rqGlow(30, b.cy, 13, TEAL, .4); cx.fillStyle = `rgba(${TEAL},.95)`; cx.beginPath(); cx.arc(30, b.cy, 3.2, 0, 7); cx.fill(); } continue; }
    if (b.cy < view.y - 40 || b.cy > view.y + view.h) continue; const on = el.classList.contains('on');
    cx.shadowColor = `rgba(${TEAL},.9)`; cx.shadowBlur = on ? 8 : 0; rqLine(rqCurve([30, top.cy + 4], [28, b.cy - 6], [32, b.cy], [46, b.cy], 1, 20), on ? TEAL : PALE, on ? 1.5 : .9, on ? .9 : .16, on ? 1 : .34); cx.shadowBlur = 0;
    cx.beginPath(); cx.arc(49, b.cy, on ? 3.2 : 2.4, 0, 7); if (on) { cx.fillStyle = `rgb(${TEAL})`; cx.fill(); rqGlow(49, b.cy, 15, TEAL, .55); } else { cx.lineWidth = 1.1; cx.strokeStyle = `rgba(${PALE},.45)`; cx.stroke(); }
    if (on && some) { const e = at(el.querySelector('.go b')), n = at($('rqName')); for (let j = 0; j < 3; j++) rqLine(rqCurve([e.r + 6, b.cy + (j - 1) * 1.4], [n.x - 14, b.cy], [e.r + 4, n.cy + 2], [n.x - 8, n.cy + 2 + (j - 1) * 1.8], 1, 22), TEAL, .8, .10, .5); }
  }
}
function rqFrameIn(at, X, Y, R, run, t, AMB, PALE) {                                        // the lines of the body into the ring; the one with the caret is lit; with no body, the address
  const el = $('rqBody'), box = at(el), L = rqLines(el, el.value, box), url = at($('rqUrl')); let hot = -1;
  if (document.activeElement === el) { hot = 0; for (let i = el.value.indexOf('\n'); i >= 0 && i < el.selectionStart; i = el.value.indexOf('\n', i + 1)) hot++; }
  if (!L.length) L.push({ i: -2, y: url.cy, x1: url.x + 60 });
  L.forEach((l, k) => {
    const u = L.length > 1 ? k / (L.length - 1) * 2 - 1 : 0, an = Math.PI - u * .85, Z = [X + Math.cos(an) * R, Y - Math.sin(an) * R], S = [Math.min(l.x1 + 9, box.r - 4), l.y], on = l.i === hot, p = rqCurve(S, [Math.max(S[0] + 40, box.r - 10), S[1]], [Z[0] - 46, Z[1]], Z);
    rqLine(p, on ? AMB : PALE, on ? 1.5 : .85, on ? .5 : .05, on ? 1 : run ? .55 : .42); if (on) rqGlow(S[0], S[1], 9, AMB, .8);
    if (run) { const f = (t / 1000 * (.8 + rqRand(k) * .5) + rqRand(k + 3)) % 1, z = p[Math.round(f * (p.length - 1))]; rqGlow(z[0], z[1], RQL_BEAD, '255,226,190', Math.sin(f * Math.PI)); }
  });
}
function rqFrameOut(at, a, X, Y, R, run, fresh, since, hue) {                               // out of the ring to the lines of the answer and to its code; a fresh one grows
  const el = $('rqAnsBody'), box = el && at(el), L = !el ? [] : a.json ? rqTreeLines(el, box) : rqLines(el, a.text, box), st = at($('rqAnsIn').querySelector('.stat b')), g = run ? 1 : 1 - Math.pow(1 - rqClamp(since / .7), 3), dim = run ? .22 : 1;
  const out = (x, y, u, k, w, al) => {
    const an = -u * .9, S = [X + Math.cos(an) * R, Y - Math.sin(an) * R], p = rqCurve(S, [S[0] + 44, S[1]], [x - 62, y], [x, y], rqClamp(g * 1.25 - k * .01)); rqLine(p, hue, w, al * dim, al * .30 * dim);
    if (fresh) { const f = rqClamp(since * 1.3 - k * .02), z = p[Math.round(f * (p.length - 1))]; rqGlow(z[0], z[1], 9, '240,255,250', Math.sin(f * Math.PI)); }
  };
  L.forEach((l, k) => out(Math.max(box.x, l.x0) - 9, l.y, L.length > 1 ? k / (L.length - 1) * 2 - 1 : 0, k, .9, .55));
  for (let j = 0; j < 4; j++) out(st.x - 8, st.cy + 4 + (j - 1.5) * 2, -1.12 - j * .03, j, j ? .8 : 1.5, .85); rqGlow(st.x - 8, st.cy + 4, 12, hue, .7 * dim);
}
function rqFrameLost(X, Y, R, run, RED) {                                                   // no answer: torn threads
  const cx = RQL.cx;
  for (let k = 0; k < 13; k++) { const u = k / 6 - 1; if (Math.abs(u) < .45) continue;
    const S = [X + Math.cos(u * .8) * R, Y + Math.sin(u * .8) * R], n = 22 + rqRand(k) * 40, E = [S[0] + n, S[1] + u * 14 + 16 + rqRand(k + 3) * 16]; rqLine(rqCurve(S, [S[0] + 18, S[1] + u * 3], [S[0] + n * .7, S[1] + u * 12 + 4], E, 1, 16), RED, .9, run ? .15 : .6, 0);
    for (let d = 0; d < 3; d++) { cx.fillStyle = `rgba(${RED},${.5 - d * .14})`; cx.fillRect(E[0] + 4 + d * 7 * rqRand(k + d), E[1] + 3 + d * 8, 1.4, 1.4); }
  }
}
