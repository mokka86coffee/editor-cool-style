// ---- the open folder's name set along the beacon ring, on its upper-left arc (about half past ten), read left to right going up ----
// An SVG <textPath> inside #ring, so it shares the ring's centre and its hue-rotate (theme / radar colour). It does not move: it is laid out
// only when the name, the beacon's place or the radar's outer radius changes (stage build, rdLayout / rdGeo, paintTag), never per frame.
// A long name first loses letter-spacing, then font size down to a floor, then is cut with an ellipsis at 40 % of the circumference.
// The baseline sits close outside the outermost drawn circle: a letter's height past the ring, or 8 px past the radar's outer ring.
// It stays off the code area, the menu, the strip and the side column; where it would cross one it is not shown.
const RN_NS = 'http://www.w3.org/2000/svg', RN_MID = -Math.PI * .73, RN_FS = 15, RN_MIN = 9, RN_SP = .42, RN_SP2 = .16, RN_BUSY = ['.ed', '.nav', '#strip', '#side', '#tag', '#gitBtn', '#cmBtn', '#term'];
const rnSvg = document.createElementNS(RN_NS, 'svg'), rnPath = document.createElementNS(RN_NS, 'path'), rnText = document.createElementNS(RN_NS, 'text'), rnTP = document.createElementNS(RN_NS, 'textPath');
rnSvg.id = 'ringName'; rnSvg.setAttribute('aria-hidden', 'true'); rnPath.id = 'ringNameArc';
rnTP.setAttribute('href', '#ringNameArc'); rnTP.setAttribute('startOffset', '50%'); rnText.setAttribute('text-anchor', 'middle');
rnText.appendChild(rnTP); rnSvg.append(rnPath, rnText); document.getElementById('ring').appendChild(rnSvg);
let rnKey = '', rnBoxes = [];
function ringName() {
  const name = (typeof rootName === 'string' ? rootName : '').trim(), L = typeof rd === 'object' && rd.lay;
  const r = Math.round(Math.max(RAD + RN_FS * 1.2, L && L.rOut && L.files.length ? L.rOut + 8 : 0)), key = [name, bx, by, r, W, H, typeof edHi === 'number' ? edHi : 0].join('|');
  if (key === rnKey) return; rnKey = key;
  rnSvg.style.display = name ? '' : 'none'; if (!name) return;
  const c = r + 60, span = Math.PI * 2 * .4, a0 = RN_MID - span / 2, a1 = RN_MID + span / 2, max = r * span;
  rnPath.setAttribute('d', `M${c + Math.cos(a0) * r} ${c + Math.sin(a0) * r}A${r} ${r} 0 0 1 ${c + Math.cos(a1) * r} ${c + Math.sin(a1) * r}`);
  rnSvg.setAttribute('width', c * 2); rnSvg.setAttribute('height', c * 2); rnSvg.removeAttribute('viewBox'); rnSvg.style.visibility = '';
  let fs = RN_FS, sp = RN_SP; const up = name.toUpperCase();
  const fit = t => { rnTP.textContent = t; rnText.style.fontSize = fs + 'px'; rnText.style.letterSpacing = sp + 'em'; return rnText.getComputedTextLength() + fs * sp <= max; };
  if (!fit(up)) { sp = RN_SP2; if (!fit(up)) { fs = Math.max(RN_MIN, Math.floor(fs * max / (rnText.getComputedTextLength() + fs * sp))); let t = up;
    while (!fit(t === up ? t : t + '…') && t.length > 1) t = t.slice(0, -1); if (t !== up) rnTP.textContent = t.trimEnd() + '…'; } }
  // the svg box shrinks to the letters (plus room for the glow); the letters' own boxes, in page coordinates, are what the radar labels
  // avoid (ringNameBoxes, scene/radar.js rdBusy) and what is tested against the code area and the menu: the arc's inside stays free
  const b = rnText.getBBox(), p = 12;
  rnSvg.setAttribute('viewBox', `${b.x - p} ${b.y - p} ${b.width + p * 2} ${b.height + p * 2}`); rnSvg.setAttribute('width', b.width + p * 2); rnSvg.setAttribute('height', b.height + p * 2);
  rnSvg.style.left = b.x - p - c + 'px'; rnSvg.style.top = b.y - p - c + 'px';
  const m = rnText.getScreenCTM(), hit = (a, q) => a.left < q.right && q.left < a.right && a.top < q.bottom && q.top < a.bottom; rnBoxes = [];
  for (let i = 0; i < rnText.getNumberOfChars(); i++) {
    const e = rnText.getExtentOfChar(i), xs = [], ys = [];
    for (const [x, y] of [[e.x, e.y], [e.x + e.width, e.y], [e.x, e.y + e.height], [e.x + e.width, e.y + e.height]]) { const q = new DOMPoint(x, y).matrixTransform(m); xs.push(q.x); ys.push(q.y); }
    rnBoxes.push({ left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) });
  }
  let bad = rnBoxes.some(g => g.left < 0 || g.top < 0 || g.right > innerWidth || g.bottom > innerHeight);
  for (const s of RN_BUSY) for (const e of bad ? [] : document.querySelectorAll(s)) {
    if (e.hidden || e.closest('[hidden]')) continue; const q = e.getBoundingClientRect(); if (q.width < 1 || q.height < 1) continue;
    if (rnBoxes.some(g => hit(g, q))) { bad = true; break; }
  }
  if (bad) { rnSvg.style.visibility = 'hidden'; rnBoxes = []; }
}
const ringNameBoxes = () => rnSvg.style.display === 'none' || document.documentElement.classList.contains('edfull') ? [] : rnBoxes;
