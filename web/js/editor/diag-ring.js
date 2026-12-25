'use strict';
/* ---------- the pictures of the errors show: the ring, the oval round a word, the wires between them ----------
   Each picture is drawn once and kept; the same call gives the same object. Nothing here is put into the page, asks for a frame or a timer:
   diag-show.js places the pictures and moves them with opacity / transform / rotate only.
   sev: 'error' red, 'warn' amber, 'ok' green.
   dgRingArt(sev) → {a, b, glow}: a, b — two layers of the ring as data URLs, 136×136 px each, the ring's radius is 52, its centre is the middle;
     they are made to turn against each other. glow — a css background, the soft light under the ring: a still node 130×130 px, its centre 36 px
     below the ring's (it is off the centre, so it must not turn with the layers).
   dgOvalArt(w, sev, hot, i) → {src, w, h}: the oval round a word w px wide, its middle is the middle of the word; hot — the brighter one of the
     chosen error; i — the number of the error, turns the bright arc so that neighbours differ.
   dgWiresArt(items, ring, lane, n = 3) → {html, d, t}: one svg for all the errors, in window px; items = [{x, y, sev, hot?, p?: {x, y}}]: x, y — the left end
     of the oval, p — the dot of the phrase (a branch from the ring to it), out: true — its place is not in view, no wires; ring = {x, y, r}; lane — x of the free lane where the wires go down.
     d[k] — the path data of the n wires of items[k], for the sparks. What belongs to items[k] is in <g data-i="k">. */
const DG_RING = {};
const DG_ART = { rgb: { error: '255,118,92', warn: '255,206,84', ok: '95,224,181' }, ovals: new Map(), wires: ['', null] };
/* a number 0..1 that is always the same for i: the picture does not change between two runs */
function dgHash(i) { const q = Math.sin(i * 127.1) * 43758.5; return q - Math.floor(q); }
/* pixels of a picture per css px; part of the keys: a window moved to another screen gets pictures of its own */
function dgDpr() { return Math.min(window.devicePixelRatio || 1, 2); }
function dgCanvas(w, h) {
  const k = dgDpr(), c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true });   // drawn by the processor: reading a picture back from the video card costs far more than the drawing
  c.width = Math.round(w * k); c.height = Math.round(h * k);
  x.setTransform(k, 0, 0, k, 0, 0); x.translate(w / 2, h / 2); x.lineCap = 'round';
  return x;
}
function dgRingArt(sev) {
  const key = sev + '@' + dgDpr(); if (DG_RING[key]) return DG_RING[key];
  const rgb = DG_ART.rgb[sev] || DG_ART.rgb.error, R = 52, ARCS = 18, STEPS = 40, PART = 5;
  const layer = from => {
    const x = dgCanvas(136, 136); x.globalCompositeOperation = 'lighter';
    for (let i = from; i < from + ARCS; i++) {
      const s = dgHash(i) * 6.283, len = 1.9 + dgHash(i + 5) * 2.4, ro = .84 + dgHash(i + 2) * .24, u = q => s + len * q / STEPS, pale = dgHash(i + 4) < .3;
      x.lineWidth = .8 + dgHash(i + 7) * .35;
      for (let q = 0; q < STEPS; q += PART) {                                   // an arc is born dark and ends bright
        x.strokeStyle = `rgba(${pale ? '255,232,214' : rgb},${.08 + (pale ? .4 : .62) * q / STEPS})`; x.beginPath();
        for (let k = q; k <= q + PART; k++) { const d = R * (ro + .05 * Math.sin(u(k) * 3 + i)); x.lineTo(Math.cos(u(k)) * d, Math.sin(u(k)) * d); }
        x.stroke();
      }
    }
    return x.canvas.toDataURL();
  };
  return DG_RING[key] = { a: layer(0), b: layer(ARCS), glow: `radial-gradient(circle closest-side, rgba(${rgb},.3), rgba(${rgb},0))` };
}
function dgOvalArt(w, sev, hot = false, i = 0) {
  const key = [Math.round(w), sev, hot ? 1 : 0, i, dgDpr()].join(), old = DG_ART.ovals.get(key); if (old) return old;
  const rgb = DG_ART.rgb[sev] || DG_ART.rgb.error, rx = Math.round(w) / 2 + 19, ry = hot ? 22 : 18, pad = 26, N = 48;
  const W = Math.ceil(rx + pad) * 2, H = (ry + pad) * 2, x = dgCanvas(W, H), k = x.getTransform().a;
  x.strokeStyle = `rgba(${rgb},.24)`; x.lineWidth = 1; x.beginPath(); x.ellipse(0, 0, rx, ry, 0, 0, 6.2832); x.stroke();
  x.shadowColor = `rgb(${rgb})`;                                                // the light is drawn into the picture, once
  for (const [from, len, wide, blur, c] of [[-1.75, 2.5, hot ? 2.6 : 1.8, hot ? 18 : 11, '255,214,190'], [1.55, 1.3, 1, 4, rgb]]) {
    x.shadowBlur = blur * k / 2;                                                // the sample's numbers are for a screen of 2 px per px; the blur knows no scale
    for (let q = 0; q < N; q++) {
      const a = Math.sin(Math.PI * q / N), s = from + i * 1.7 + len * q / N;
      x.strokeStyle = `rgba(${c},${a})`; x.lineWidth = wide * (.35 + a * .8);
      x.beginPath(); x.ellipse(0, 0, rx, ry, 0, s, s + len / N + .02); x.stroke();
    }
  }
  const art = { src: x.canvas.toDataURL(), w: W, h: H };
  if (DG_ART.ovals.size >= 60) DG_ART.ovals.clear();                            // a long day of errors does not pile up pictures
  DG_ART.ovals.set(key, art);
  return art;
}
function dgThread(o, ring, lane, e, i, n) {                                     // thread i of the n from error e, whose place begins at o, to the ring: {d, p: its four points, o: its px off the middle}
  const f = v => Math.round(v * 10) / 10, at = p => f(p[0]) + ' ' + f(p[1]), s = i + e * 20, t = n > 1 ? i / (n - 1) - .5 : 0;   // the wires are spread evenly, with a small shake
  const u = .15 + (o.y - ring.y) / innerHeight * .75 + t * .2 + (dgHash(s + 3) - .5) * .1, w = Math.sin(s * 2.4) * 5;
  const z = [ring.x + Math.cos(u) * ring.r, ring.y + Math.sin(u) * ring.r], dy = o.y + t * 5 - z[1], g = dy < 0 ? -1 : 1, y = z[1] + g * Math.max(40, Math.abs(dy));   // an almost flat one is drawn 40 px high and pressed by dgBend
  const p = [[o.x, y], [lane - 4 + w, y + w], [lane + 14 + w, z[1] + 34 * g], z];
  return { p, o: t * 5, d: `M${at(p[0])}C${at(p[1])} ${at(p[2])} ${at(p[3])}` };
}
/* the same thread with its far end at x, y: the end at the ring stands, the rest is stretched. A scale and no new `d`: browsers move a transform smoothly by themselves, `d` not all of them */
function dgScale(t, x, y) { const [a, , , z] = t.p, k = (y + t.o - z[1]) / (a[1] - z[1]); return [(x - z[0]) / (a[0] - z[0]), Math.abs(k) < .004 ? .004 : k]; }
const dgBend = (t, x, y) => `scale(${dgScale(t, x, y).map(v => v.toFixed(4)).join()})`;
function dgWiresArt(items, ring, lane, n = 3) {
  const key = JSON.stringify([items, ring, lane, n, innerWidth, innerHeight]); if (DG_ART.wires[0] === key) return DG_ART.wires[1];
  const f = v => Math.round(v * 10) / 10, at = p => f(p[0]) + ' ' + f(p[1]), cubic = (a, b, c, z) => `M${at(a)}C${at(b)} ${at(c)} ${at(z)}`;
  let defs = '', body = ''; const threads = [];
  /* the colour runs along the wire from a (dim) to z (bright); the ends are in px, for a flat wire has no box to measure by */
  const ink = (id, a, z, rgb, from, to) => {
    defs += `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${f(a[0])}" y1="${f(a[1])}" x2="${f(z[0])}" y2="${f(z[1])}"><stop stop-color="rgb(${rgb})" stop-opacity="${from}"/><stop offset="1" stop-color="rgb(${rgb})" stop-opacity="${to}"/></linearGradient>`;
    return `url(#${id})`;
  };
  const d = items.map((o, e) => {
    const rgb = DG_ART.rgb[o.sev] || DG_ART.rgb.error, dy = o.y - ring.y, out = [];
    const mid = .15 + dy / innerHeight * .75, end = [ring.x + Math.cos(mid) * ring.r, ring.y + Math.sin(mid) * ring.r];
    const c = ink('dgW' + e, [o.x, o.y], end, rgb, o.hot ? .6 : .35, o.hot ? 1 : .75);
    body += `<g data-i="${e}">`;
    const own = threads[e] = o.out ? [] : Array.from({ length: n }, (_, i) => dgThread(o, ring, lane, e, i, n));
    if (own.length) body += `<g class="ths${o.gone ? ' gone' : ''}" data-k="${e}">` + own.map((t, i) => {   // .lv: the one that follows the error while the code scrolls
      out.push(t.d); return `<path class="th${i === n >> 1 ? ' lv' : ''}" data-t="${i}" style="transform-origin:${t.p[3].map(f).join('px ')}px;transform:${dgBend(t, o.x, o.y)}" d="${t.d}" stroke="${c}" stroke-width="${o.hot ? 1.5 : 1.1}"/>`;
    }).join('') + '</g>';
    if (o.p) {
      const a = [ring.x - ring.r * .98, ring.y + ring.r * .2], z = [o.p.x, o.p.y];
      body += `<path d="${cubic(a, [z[0] - 6, a[1] - 6], [z[0] - 16, a[1] + (z[1] - a[1]) * .55], z)}" stroke="${ink('dgB' + e, a, z, rgb, .55, .95)}" stroke-width="${o.hot ? 1.5 : 1.1}"/>`;
      defs += `<radialGradient id="dgD${e}"><stop stop-color="rgb(${rgb})" stop-opacity=".8"/><stop offset="1" stop-color="rgb(${rgb})" stop-opacity="0"/></radialGradient>`;
      body += `<circle cx="${f(z[0])}" cy="${f(z[1])}" r="${o.hot ? 15 : 9}" fill="url(#dgD${e})"/><circle cx="${f(z[0])}" cy="${f(z[1])}" r="${o.hot ? 3 : 2.2}" fill="rgb(${rgb})"/>`;
    }
    body += '</g>';
    return out;
  });
  const html = `<svg id="dgWires" width="100%" height="100%" fill="none" stroke-linecap="round" style="position:absolute;inset:0;overflow:visible;pointer-events:none"><defs>${defs}</defs>${body}</svg>`;
  DG_ART.wires = [key, { html, d, t: threads }];
  return DG_ART.wires[1];
}
