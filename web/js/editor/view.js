'use strict';
// ---- view: only the lines on screen are painted ----
let lang = langOf('x.txt'), starts = [0], states = [0], nLines = 1, LH = 18, CHW = 6, drawQ = 0;
// ---- pinned context ----
const stick = document.createElement('div'); stick.id = 'stick'; stick.hidden = true; $('ed').appendChild(stick); let stickKey = '';
const STICK_MAX = 3, indentOf = l => { let n = 0; for (let i = 0; i < l.length; i++) { const c = l[i]; if (c === ' ') n++; else if (c === '\t') n += 4; else break; } return n; };
const lineText = (i, v) => v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length);
function ancestors(at, v) {                                                                // the lines that open the blocks line `at` sits in, outermost first: by indentation, so it works for braces and for Python alike
  const out = []; let lim = -1, i = at;
  for (; i < nLines && i < at + 200; i++) { const l = lineText(i, v); if (l.trim()) { lim = indentOf(l) + (/^\s*[}\])]/.test(l) ? 1 : 0); break; } }
  for (let k = Math.min(at, i) - 1; k >= 0 && lim > 0; k--) {
    const l = lineText(k, v), t = l.trim(); if (!t) continue; const n = indentOf(l); if (n >= lim) continue;
    if (/^\}\s*(else|catch|finally)\b/.test(t)) { out.unshift(k); lim = n; continue; }          // "} else {" is the header of what follows it
    if (/^[}\])]/.test(t)) { lim = n + 1; continue; }                                        // any other closing line: what opened it is at the same depth
    if (/([{(\[:=,]|=>)\s*(\/\/.*)?$/.test(t) && !/^(\/\/|#|\*|\/\*|<!--)/.test(t)) out.unshift(k);   // only lines that open something: a statement carried over to the next line is not a block
    lim = n;
  }
  return out;
}
function stickPaint(top, v) {
  let anc = [];
  if (cur && top > 1) { const first = Math.floor(top / LH); let n = 0; for (let pass = 0; pass < 3; pass++) { anc = ancestors(first + n, v).filter(k => k < first + n).slice(0, STICK_MAX); if (anc.length === n) break; n = anc.length; } }
  const key = anc.length ? cur.path + ':' + anc.join(',') + ':' + anc.map(k => starts[k + 1] - starts[k]).join(',') : '';
  if (key === stickKey) return; stickKey = key; stick.hidden = !anc.length;
  stick.innerHTML = anc.map(k => `<span class="sl" data-l="${k + 1}" title="строка ${k + 1}"><u>${k + 1}</u>${paint(lineText(k, v), states[k], lang) || ' '}</span>`).join('');
}
stick.addEventListener('mousedown', e => { const sl = e.target.closest('.sl'); if (sl) { e.preventDefault(); gotoLine(+sl.dataset.l); ta.focus({ preventScroll: true }); } });
stick.addEventListener('wheel', e => { edBody.scrollTop += e.deltaY; }, { passive: true });
function measure() {
  // a whole number of pixels per line: fractional line heights are snapped differently by the two layers, and over thousands of lines the caret drifts off its text
  LH = Math.max(10, Math.round(parseFloat(getComputedStyle(hl).fontSize) * 1.85)); $('ed').style.setProperty('--lh', LH + 'px');
  { const cs = getComputedStyle(hl); stick.style.fontFamily = cs.fontFamily; stick.style.fontSize = cs.fontSize; stick.style.fontWeight = cs.fontWeight; stick.style.letterSpacing = cs.letterSpacing; stick.style.tabSize = cs.tabSize; stick.style.textTransform = cs.textTransform; stickKey = '~'; }
  // a long sample: the piece of a long line is placed tens of thousands of characters in, where the error of a short one adds up to pixels
  const s = document.createElement('span'); s.textContent = '0'.repeat(5000); s.style.visibility = 'hidden'; hl.appendChild(s); CHW = s.getBoundingClientRect().width / 5000 || 6; s.remove();
  { const cs = getComputedStyle(hl); TAB = +cs.tabSize || 4; wideW.clear(); wideCtx.font = cs.font; wideCtx.letterSpacing = cs.letterSpacing; }
}
function rescan() {
  const r = scan(ta.value, lang); starts = r.starts; states = r.states; nLines = starts.length;
  edIn.style.height = nLines * LH + Math.round((parseFloat(getComputedStyle(edBody).maxHeight) || edBody.clientHeight) * .6) + 'px';      // room below the last line, so the end of the file scrolls up out of the dissolving zone
  edIn.style.width = Math.max(edBody.clientWidth, Math.ceil((r.maxLen + 8) * CHW) + 48) + 'px';
}
function lineAt(off) { let a = 0, b = nLines - 1; while (a < b) { const m = (a + b + 1) >> 1; if (starts[m] <= off) a = m; else b = m - 1; } return a; }
function caret() { const at = ta.selectionDirection === 'backward' ? ta.selectionStart : ta.selectionEnd, ln = lineAt(at); return [ln, at - starts[ln]]; }
const LONG = 2000;                                                                         // longer lines (minified files) are not coloured, and only the part of them in view is laid out: shadowed text 100 000 characters wide takes seconds to paint
let TAB = 4; const wideW = new Map(), wideCtx = document.createElement('canvas').getContext('2d');   // the width of each character outside ASCII, measured once in the layer's font
function longPiece(l) {                                                                    // the piece of a long line around the visible part, plain, moved to where it stands in the line
  const from = edBody.scrollLeft - 200 * CHW, to = edBody.scrollLeft + edBody.clientWidth + 200 * CHW;
  let x = 0, k = 0, c0 = -1, x0 = 0;
  while (k < l.length && x < to) {                                                         // by code points, so the piece never cuts a surrogate pair
    if (c0 < 0 && x >= from) { c0 = k; x0 = x; }
    const c = l.charCodeAt(k), n = c >= 0xd800 && c < 0xdc00 ? 2 : 1;
    if (c === 9) x += (TAB - Math.round(x / CHW) % TAB) * CHW;                            // to the next tab stop, as the textarea does
    else if (c < 128) x += CHW;
    else { const ch = l.substr(k, n); let w = wideW.get(ch); if (w === undefined) wideW.set(ch, w = wideCtx.measureText(ch).width); x += w; }
    k += n;
  }
  if (c0 < 0) { c0 = k; x0 = x; }
  return `<span data-c0="${c0}" style="margin-left:${x0.toFixed(2)}px">${esc(l.slice(c0, k))}</span>`;
}
function draw() {
  drawQ = 0;
  const top = edBody.scrollTop, a = Math.max(0, Math.floor(top / LH) - 4), b = Math.min(nLines, Math.ceil((top + edBody.clientHeight) / LH) + 4), v = ta.value, [ln, col] = caret();
  let html = '';
  const lv = cur && cur.lv && cur.lv.items.size ? cur.lv : null, mk = cur && cur.marks;
  for (let i = a; i < b; i++) { const l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length); const f = mk ? mk[i] | (i === nLines - 1 && mk[nLines] ? 8 : 0) : 0; html += `<span class="l${i === ln ? ' cur' : ''}${f & 2 ? ' mm' : f & 1 ? ' ma' : ''}">${l.length > LONG ? longPiece(l) : paint(l, states[i], lang) || ' '}${lv && lv.items.has(i + 1) ? liveNote(lv, i + 1) : ''}${i === ln ? '<i></i>' : ''}${f & 4 ? '<s class="dl"></s>' : ''}${f & 8 ? '<s class="dl b"></s>' : ''}</span>`; }
  hl.style.transform = `translateY(${a * LH}px)`; hl.innerHTML = html; stickPaint(top, v);
  posEl.textContent = cur ? `стр ${ln + 1} · кол ${col + 1}` : '';
}
const queueDraw = () => { if (!drawQ) drawQ = requestAnimationFrame(draw); };
function reveal() {                                                                        // keep the caret line in the clear part of the strip
  const [ln, col] = caret(), y = ln * LH, h = edBody.clientHeight, x = 16 + col * CHW, w = edBody.clientWidth;
  if (y < edBody.scrollTop + LH) edBody.scrollTop = Math.max(0, y - LH); else if (y + LH > edBody.scrollTop + h * .62) edBody.scrollTop = y + LH - h * .62;
  if (x < edBody.scrollLeft + 30) edBody.scrollLeft = Math.max(0, x - 90); else if (x > edBody.scrollLeft + w - 50) edBody.scrollLeft = x - w + 130;
}
function relayout() { measure(); rescan(); draw(); }
