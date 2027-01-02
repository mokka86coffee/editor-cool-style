'use strict';
// ---- the butterfly and the five buttons of «камин» (#kmFly): what opens the windows in place of GIT, COMMIT, ЗАПРОСЫ and the star of the menu. Four wings on a disc — the files, git, the search in the
// project, the commit; the buttons under it — the terminal, the agent, the functions, the requests, the settings. Each does what the key or the old button does (KMF), nothing new is asked of the server.
// A wing and the figure of a button are paper flaps over an orange cut; how far they are open is --q of fly.css, by a class; the motion is that of CSS, no frame and no timer of its own.
// kmFlyBuild: from buildRest (stage.js), for a theme and a size of the window; kmFlyDrop: the theme goes (drop, scene.js); kmSync: the classes, by what is open now. The numbers are those of the mock-up ----
const kmFly = $('kmFly'), KM_NAME = { files: 'файлы', git: 'git', find: 'поиск', commit: 'коммит', run: 'терминал', agent: 'агент', db: 'запросы', set: 'настройки', fun: 'функции' };
const KM_KEY = { files: 'Cmd/Ctrl + G', find: 'Cmd/Ctrl + Shift + F', commit: 'Alt + K', fun: 'Alt + S' }, KM_WINGS = ['files', 'git', 'find', 'commit'];
const KM_PUCK = { run: [.059, .815, 68], agent: [.112, .8, 58], db: [.147, .874, 46], set: [.09, .906, 76], fun: [.16, .781, 54] };    // the middle, in the window, and the size, in U; the order is that of the row
// the volume: a, b the fill, sh the shadow, so, hi, ed, lo: how dense the shadow, the light, the rim and the dark inside the edge are. The paper: hi … lo of a flap, the orange of the cut, sa the soft shadow, rim, ed the edge in the cut
const KM_MAT = { light: { a: '#fdfdfe', b: '#e3e4e8', sh: '58,64,72', so: .38, hi: 1, ed: .9, lo: .21 }, dark: { a: '#33373b', b: '#1b1d20', sh: '0,0,0', so: .62, hi: .1, ed: .13, lo: .5 } };
const KM_PAPER = { light: { hi: [255, 255, 255], lo: [196, 199, 204], o1: [255, 84, 0], o2: [255, 138, 10], o3: [150, 58, 0], sh: '#2b3036', sa: .3, rim: .95, ed: '#2a0e00' },
  dark: { hi: [66, 70, 75], lo: [24, 26, 29], o1: [255, 92, 8], o2: [255, 150, 40], o3: [176, 66, 0], sh: '#000', sa: .62, rim: .26, ed: '#000' } };

// ---- the figures, 200 × 200. A piece: d its outline, o and a the line it is folded along (a point, a turn in degrees), s the side it lies on, w how far it reaches ----
const km2 = v => +v.toFixed(2), kmRot = (x, y, a) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];
function kmLens(x, y, L, deg, tip) {
  const r = L / 2 / Math.sin(tip * Math.PI / 360), [dx, dy] = kmRot(0, -L, deg * Math.PI / 180), w = r - Math.sqrt(r * r - L * L / 4);
  return [-1, 1].map(s => ({ d: `M${x} ${y}A${km2(r)} ${km2(r)} 0 0 ${s < 0 ? 1 : 0} ${km2(x + dx)} ${km2(y + dy)}Z`, o: [x, y], a: deg, s, w }));
}
const kmBoth = (w, l, r) => [{ d: l, o: [100, 100], a: 0, s: -1, w }, { d: r, o: [100, 100], a: 0, s: 1, w }];
const KM_FIG = {
  run: () => kmBoth(74, 'M100 26H26V174H100Z', 'M100 26H174V174H100Z'),
  agent: () => kmBoth(78, 'M100 22A78 78 0 0 0 22 100V178H100Z', 'M100 22A78 78 0 0 1 100 178Z'),
  db: () => [1, 0, -1].flatMap(k => kmLens(18, 100 + k * 46, 164, 90, 64)),
  fun: () => [...kmLens(100, 188, 92, 0, 58), ...kmLens(97, 150, 84, -58, 58), ...kmLens(103, 128, 84, 58, 58)],
  set: () => [0, 1, 2, 3, 4, 5].flatMap(k => { const q = kmRot(0, -5, k * Math.PI / 3); return kmLens(km2(100 + q[0]), km2(100 + q[1]), 82, k * 60, 59); }),
};
// the same light on every piece: how much it is turned from it (h) darkens the flap and brightens the cut. Of each: the soft shadow on the sheet, the cut, the shadow of the flap in it, the flap
function kmPieces(G, id, T, blur) {
  const mix = (a, b, t) => `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * t))})`, grad = (i, at, st) => `<linearGradient id="${i}" ${at}>${st.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`;
  let defs = `<filter id="${id}s" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter><filter id="${id}t" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="${blur}"/></filter>`, out = '';
  G.forEach((p, k) => {
    const a = p.a * Math.PI / 180, c = Math.cos(a) * p.s, s = Math.sin(a) * p.s, h = Math.min(1, Math.max(0, c * .93 - s * .36)), i = id + k, [x, y] = p.o;
    defs += `<clipPath id="${i}c"><path d="${p.d}"/></clipPath>` + grad(i + 'f', `gradientUnits="userSpaceOnUse" x1="${x}" y1="${y}" x2="${km2(x + c * p.w)}" y2="${km2(y + s * p.w)}"`, [[0, mix(T.hi, T.lo, h * .1 + (1 - h) * .035)], [.34, mix(T.hi, T.lo, h * .3)], [1, mix(T.hi, T.lo, h * .92)]])
      + grad(i + 'o', 'x1="0" y1="0" x2="0" y2="1"', [[0, mix(T.o3, T.o1, .18 + h * .82)], [1, mix(T.o3, T.o2, .22 + h * .78)]]);
    out += `<g style="--a:${p.a}deg;--sa:${km2(T.sa * (1 - h * .55))};--i:${k};--o:${x}px ${y}px"><g filter="url(#${id}s)"><path class="out" d="${p.d}" fill="${T.sh}"/></g><path d="${p.d}" fill="url(#${i}o)"/>`
      + `<g clip-path="url(#${i}c)"><g filter="url(#${id}t)"><path class="in" d="${p.d}" fill="${T.ed}"/></g></g><path class="fl" d="${p.d}" fill="url(#${i}f)" stroke="#fff" stroke-opacity="${km2(T.rim * (.35 + h * .65))}" vector-effect="non-scaling-stroke"/></g>`;
  });
  return `<defs>${defs}</defs>${out}`;
}
// a round body, r its radius, h its height, in a box of 2r + 1: the blurred bands inside its edge are radial gradients, as those of the paper (kmDisc, paper.js); dn: pressed in, the light the other way round and no shadow outside
function kmVol(el, r, h, T, dn) {
  const c = r + .5, s = h * .3 * Math.SQRT2, w = h * .45, k = dn ? -1 : 1, n = v => v.toFixed(2), px = v => n(v) + 'px';
  const band = (dx, dy, rgb, a) => `radial-gradient(circle at ${px(c + dx)} ${px(c + dy)}, ${Array.from({ length: 17 }, (_, i) => { const d = h * 1.4 * (i / 8 - 1); return `rgba(${rgb},${Math.max(0, a * (kmErf((d + w) / s) - kmErf((d - w) / s)) / 2).toFixed(3)}) ${px(r + d)}`; }).join(', ')})`;
  const [x, y, l] = [r * .62, r * .78, Math.hypot(.62, .78)], deg = 180 + Math.atan2(x, y) * 180 / Math.PI, half = r * l, full = c * (Math.abs(Math.sin(deg * Math.PI / 180)) + Math.abs(Math.cos(deg * Math.PI / 180)));   // the line of the fill: from the upper right to the lower left, 2 · half long; that of CSS is longer
  const at = v => n(50 + v / full * 50) + '%', [a, b] = dn ? [T.b, T.a] : [T.a, T.b];
  el.style.background = [band(k * h * .42, -k * h * .46, T.sh, T.lo * (dn ? 1.5 : 1)), band(-k * h * .3, k * h * .34, '255,255,255', T.hi), `linear-gradient(${n(deg)}deg, ${a} ${at(-half)}, ${b} ${at(half)})`].join(', ');
  el.style.boxShadow = `inset 0 0 0 var(--rim, 1px) rgba(255,255,255,${T.ed})` + (dn ? '' : `, ${px(h * .55)} ${px(-h * .6)} ${px(h * 1.9)} rgba(255,255,255,${n(T.hi * .8)}), ${px(-h * .8)} ${px(h)} ${px(h * 1.9)} rgba(${T.sh},${T.so})`);
}

// ---- what opens what: [is it open, open, close]. The left ones stand in one place: a new one closes the one before it, by its own function ----
const kmHtml = document.documentElement;
const KMF = {
  files: [() => oc.on, () => ocToggle(), () => ocClose(true)],
  git: [() => gitOpen, () => gitToggle(true), () => gitToggle(false)],
  find: [() => !$('peek').hidden && pk.scope !== 'file', () => peekOpen('proj'), () => peekClose()],       // in the file (Cmd+F) it is the same window: a click makes it the one of the project
  commit: [() => !$('cm').hidden, () => cmOpen(), () => cmClose()],
  run: [() => tm.on, () => termToggle(true), () => termToggle(false)],
  agent: [() => false, () => flash('агента пока нет')],
  fun: [() => RP.shown, kmFun, () => { if (RAIL.mm) railTreeToggle(); }],
  db: [() => !$('rq').hidden, () => rqOpen(), () => rqClose()],
  set: [() => kmHtml.classList.contains('side-open'), () => { if (dgOn && dgOn.items) dgOff(); sideOpen(); sideLeave(); }, () => { clearTimeout(sideT); sideShut(); }],   // sideLeave: the mouse has not been in the menu, nothing else would fold it
};
const KM_LEFT = ['commit', 'files', 'find', 'fun', 'set'];                                  // the commit first: while it is open the tree of functions does not answer
function kmClear(k) { if (kmEd.o) dgOff(); if (pk.view === 'km') peekClose(); for (const o of KM_LEFT) if (o !== k && KMF[o][0]()) KMF[o][2](); if (k !== 'fun' && k !== 'git' && RAIL.mm) KMF.fun[2](); }   // the tree asked for and hidden by the commit would come back over the new one. Also from ocOpen (octo.js): Cmd+G is the wing
function kmGo(k) {
  const [is, open, close] = KMF[k]; if (is()) return close();
  if (k === 'git' || KM_LEFT.includes(k)) kmClear(k);
  open();
}
// the tree of functions is asked for, not switched over: behind the commit it stays asked for (RAIL.mm)
function kmFun() {
  if (!RAIL.mm) railTreeToggle(); if (!RAIL.mm || dgOn && dgOn.items) return;
  if (!cur || !railLangOf(cur.path) || RAIL.doc === cur && !RAIL.list.length) { RAIL.mm = 0; rpTell(); flash('в файле нет функций'); }   // else it would open by itself in another file
}
function kmSync() {
  kmDialSync();                                                                              // before the classes: the functions step aside for the tree of files and the search
  const set = (k, c, v) => kmBtn[k].classList.toggle(c, !!v);
  for (const k in KMF) { const o = KMF[k][0](); set(k, 'on', o); if (o) kmNm[k].classList.remove('see'); }
  set('git', 'nil', !(branchNow && branchNow.branch && branchNow.ahead)); set('commit', 'nil', !$('cmBtn').classList.contains('has'));
  // a window that lies on the place of the butterfly: it goes to the corner, the buttons into a row, over the windows. Any search in its window; the one over the code leaves it where it is. Git covers all, the settings do not reach it
  kmHtml.classList.toggle('km-cor', kmOn() && (oc.on || !$('cm').hidden || !$('peek').hidden || RP.shown || kmEd.o)); kmFly.classList.toggle('off', !$('rq').hidden); kmRuSync(); kmWireSync();   // the scale of the lines goes round the disc; the terminal has come or gone
  const e = $('gitBranch'), t = ['git · Alt + G', e.textContent, e.title].filter(Boolean).join('\n'); if (kmBtn.git.title !== t) kmBtn.git.title = t;   // the branch, what is not sent, the marks: they stood on the button GIT
}

// ---- the layer ----
const kmBtn = {}, kmNm = {}; let kmEye = null;
function kmFlyMake() {
  kmFly.innerHTML = '<div id="kmPk"></div><div id="kmBf">' + KM_WINGS.map(k => `<button type="button" class="kw" data-k="${k}"><i class="out"></i><span><i class="in"></i></span><i class="fl"></i></button>`).join('') + '<svg viewBox="0 0 200 200"></svg></div>'
    + Object.keys(KM_PUCK).map(k => `<button type="button" class="kb" data-k="${k}"><i class="up"></i><i class="dn"></i><svg viewBox="0 0 200 200"></svg></button>`).join('') + Object.keys(KM_NAME).map(k => `<span class="nm" data-k="${k}">${KM_NAME[k]}</span>`).join('');
  kmFly.append(kmGrip);                                                                     // the line of the terminal is pulled by it (wire.js)
  for (const b of kmFly.querySelectorAll('button')) { const k = b.dataset.k; kmBtn[k] = b; b.setAttribute('aria-label', KM_NAME[k]); if (KM_KEY[k]) b.title = KM_NAME[k] + ' · ' + KM_KEY[k]; }
  for (const s of kmFly.querySelectorAll('.nm')) kmNm[s.dataset.k] = s;
  const key = e => { const b = e.target.closest && e.target.closest('button'); return b ? b.dataset.k : ''; }, name = k => { for (const n in kmNm) kmNm[n].classList.toggle('see', n === k && !kmBtn[n].classList.contains('on')); };
  kmFly.addEventListener('mouseover', e => name(key(e))); kmFly.addEventListener('mouseleave', () => name(''));
  kmFly.addEventListener('focusin', e => { if (e.target.matches(':focus-visible')) name(key(e)); }); kmFly.addEventListener('focusout', () => name(''));
  kmFly.addEventListener('mousedown', e => e.preventDefault());                              // the caret stays in the code
  kmFly.addEventListener('click', e => { const k = key(e); if (k) kmGo(k); });
}
function kmFlyBuild() {
  const kind = SC().kamin, T = KM_MAT[kind], P = KM_PAPER[kind]; if (!T) return; if (!kmFly.firstChild) kmFlyMake();
  const U = Math.min(H / 900, W / 1300), R = 106 * U, cx = W * .2, cy = H * .59, st = (e, o) => { for (const k in o) e.style.setProperty(k, typeof o[k] === 'number' ? km2(o[k]) + 'px' : o[k]); };
  const pkEl = $('kmPk'), bf = $('kmBf'), r = R * .96, u = R / 165 * .74, by0 = cy + R * .18;
  st(pkEl, { left: cx - r - .5, top: cy - r - .5, width: r * 2 + 1, height: r * 2 + 1 }); kmVol(pkEl, r, 13 * R / 100, T);
  bf.style.setProperty('--u', u.toFixed(4) + 'px'); st(bf, { left: cx, top: by0 });
  bf.lastChild.innerHTML = kmPieces(kmLens(100, 100 + 168 / 1.618 ** 2, 103.83, 0, 16), 'kmB', P, 3.4);   // the body between the wings: shut but for a hair
  const s0 = 55 / R; st(pkEl, { '--go': `translate(${km2(89 - cx)}px, ${km2(76 - cy)}px) scale(${s0.toFixed(4)})`, '--rk': 1 / s0 }); st(bf, { '--go': `translate(${km2(89 - cx)}px, ${km2(76 + 55 * .18 - by0)}px) scale(${s0.toFixed(4)})` });   // --go: the way to the corner
  for (const k of KM_WINGS) st(kmNm[k], { '--x': cx, '--y': cy - R - 33, '--cx': 89, '--cy': 140 });
  let n = 0;
  for (const k in KM_PUCK) {
    const [x, y, s] = KM_PUCK[k], b = kmBtn[k], z = s * U * .95, q = z * .46, X = x * W, Y = y * H;
    st(b, { left: X - q - .5, top: Y - q - .5, width: q * 2 + 1, height: q * 2 + 1 });
    kmVol(b.children[0], q, 17 * z / 200, T); kmVol(b.children[1], q, 17 * z / 200, T, true);
    st(b.lastChild, { width: z / 2, height: z / 2 }); b.lastChild.innerHTML = kmPieces(KM_FIG[k](), 'km' + k, P, 4);
    const rx = 55 + 62 * n++, rs = 44.65 / z; st(b, { '--go': `translate(${km2(rx - X)}px, ${km2(H - 62 - Y)}px) scale(${rs.toFixed(4)})`, '--rk': 1 / rs });
    st(kmNm[k], { '--x': W * .147 + 28 * U, '--y': H * .906 - 9, '--cx': rx, '--cy': H - 62 + 44.65 / 2 + 11 });
  }
  kmWireBuild(); kmSeBuild(); kmDialFit(); kmFsFit();
  if (!kmEye) { kmEye = new MutationObserver(kmSync); for (const id of ['oc', 'cm', 'rq', 'peek', 'term', 'gitView']) kmEye.observe($(id), { attributes: true, attributeFilter: ['hidden'] }); kmEye.observe(kmHtml, { attributes: true, attributeFilter: ['class'] }); }
  kmSync();
}
function kmFlyDrop() { if (kmEye) kmEye.disconnect(); kmEye = null; kmHtml.classList.remove('km-cor'); kmWireDrop(); kmSeDrop(); }   // kmSync has the last word of a window opened in «камин» and of a size of the window
on('branch', () => { if (kmEye) kmSync(); });
if (W && SC().kamin) kmFlyBuild();                                                          // the page was built before this file came
