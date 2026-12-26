'use strict';
// ---- the windows of a light scene (SC().light, «пыль»). The windows are written for a dark ground, like the whole page; the layers of the main screen are inverted by a filter (own.css),
// a window is not: a filter over a big scrolled box costs a repaint of it all. In its place every rule that gives a window a colour gets a light twin, once, when the theme comes on:
// the same selector (it only matches inside LT_WIN), the same order, the colours turned by ltText / ltBack. The twins stand in one sheet, #lightCss, off in the other themes and not made before
// the first light one. So a new window needs its name in LT_WIN (and in the list of own.css) and no colours of its own. git.html loads this file too: there the whole page is a window ----
const LT_WIN = '#cm, #gitView, #ses, #wPop, #wPos, #peek, #df, #rv, #pal, #oc, #pocket, #cmp, #uiErr, #fpsMeter, #rq';
const LT_ACC = [190, 72, 45], LT_RED = '#c4123c';                                         // the accent as it is on the screen; an error is another red
const LT_PROP = /^(--|color$|background|border|outline|box-shadow$|text-shadow$|fill$|stroke$|caret-color$|scrollbar-color$|text-decoration)/;
const LT_SYN = /^--s([xkfdptqvsnczo]|b\d)$/;                                               // the palette of the code (syntax.css)
const ltY = c => .213 * c[0] + .715 * c[1] + .072 * c[2], ltFit = v => Math.round(Math.min(255, Math.max(0, v)));
// what the filter of own.css makes of a colour: brightness(k) invert(1) hue-rotate(180deg)
function ltTurn(c, k) { const i = c.map(v => 255 - Math.min(255, v * k)), y = 2 * ltY(i); return i.map(v => ltFit(y - v)); }
const ltTeal = c => c[1] > 200 && c[2] > 190 && c[0] < 155 && c[1] - c[0] > 100, ltHot = c => c[0] > 239 && c[1] > 109 && c[1] < 181 && c[2] < 112;
const ltDot = c => ['255,95,87', '254,188,46', '40,200,64'].includes(c.join());            // the three lights of a title bar stay
function ltText(c) {                                                                       // letters: dark ink, the pale hints not paler than a middle grey
  if (ltTeal(c) || ltHot(c)) return LT_ACC;
  const o = ltTurn(c, 1.3); if (ltY(c) < 45) return ltBack(c);
  const y = ltY(o), k = y > 95 ? (95 + (y - 95) * .4) / y : 1; return o.map(v => ltFit((18 + v * .93) * k));
}
function ltBack(c) {                                                                       // grounds and lines: near black is paper, a tone keeps its hue
  if (ltDot(c)) return c; if (ltTeal(c) || ltHot(c)) return LT_ACC;
  const o = ltTurn(c, 1); return ltY(c) < 45 ? [o[0] * .985, o[1] * .985, o[2] * .955].map(ltFit) : o;
}
function ltColour(prop, c, a) {
  if (LT_SYN.test(prop)) return [ltTurn(c, 1.3), a];                                        // to the letter what the editor shows
  if (prop === 'box-shadow') return ltY(c) < 45 ? [[40, 48, 50], a * .28] : ltY(c) > 230 ? [c, a] : [ltBack(c), a * .5];
  if (/^(border|outline)/.test(prop)) return [ltBack(c), ltY(c) > 90 ? Math.min(1, a * 1.7) : a];
  return [/^background/.test(prop) || prop === '--bg' ? ltBack(c) : ltText(c), a];
}
const LT_COL = /url\([^)]*\)|"[^"]*"|#[0-9a-f]{3,8}\b|rgba?\(\s*[\d.]+[\s,]+[\d.]+[\s,]+[\d.]+\s*(?:[,/]\s*[\d.]+%?\s*)?\)|(?<![\w-])(?:white|black)(?![\w-])/gi;
function ltValue(prop, val) {
  if (prop === 'text-shadow') return 'none';                                               // a glow and an engraved edge are for the dark
  if (prop.startsWith('--') && /^\s*\d+\s*,\s*\d+\s*,\s*\d+\s*$/.test(val)) return ltTurn(val.split(',').map(Number), 1.3).join();   // a triplet for rgba(var(--c), …)
  return val.replace(LT_COL, m => {
    let c, a = 1;
    if (/^(url|")/i.test(m)) return m;
    if (m[0] === '#') { let h = m.slice(1); if (h.length < 5) h = h.replace(/./g, '$&$&'); c = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); if (h.length > 6) a = parseInt(h.slice(6), 16) / 255; }
    else if (/^[wb]/i.test(m)) c = /^w/i.test(m) ? [255, 255, 255] : [0, 0, 0];
    else { const n = m.match(/[\d.]+%?/g); c = n.slice(0, 3).map(Number); if (n[3]) a = n[3].endsWith('%') ? parseFloat(n[3]) / 100 : +n[3]; }
    const [o, b] = ltColour(prop, c, a); return b === 1 ? `rgb(${o})` : `rgba(${o},${+b.toFixed(3)})`;
  });
}
function ltSplit(s, sep) {                                                                  // cut at sep, but not inside brackets or quotes
  const out = []; let d = 0, q = '', from = 0;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { if (ch === '\\') i++; else if (ch === q) q = ''; } else if (ch === '"' || ch === "'") q = ch; else if (ch === '(' || ch === '[') d++; else if (ch === ')' || ch === ']') d--;
    else if (ch === sep && !d) { out.push(s.slice(from, i)); from = i + 1; }
  }
  out.push(s.slice(from)); return out.map(x => x.trim()).filter(Boolean);
}
const ltDecls = st => ltSplit(st.cssText, ';').map(x => { const i = x.indexOf(':'); return [x.slice(0, i).trim(), x.slice(i + 1).trim()]; });
const LT_ROOT = /^(:root|html|\[data-syn="\d+"\])(\[[^\]]*\]|\.[\w-]+|:not\([^)]*\)|:is\([^)]*\))*$/;    // the page itself: its variables are given again to the windows
function ltTwins(sheets, win) {
  const frames = new Map(), at = win && `:where(${win}, :is(${win}) *)`;
  const each = (rules, f) => { for (const r of rules) { if (r.type === CSSRule.KEYFRAMES_RULE) f(r); else if (r.cssRules && r.cssRules.length && !r.selectorText) each(r.cssRules, f); } };
  const lists = sheets.map(s => { try { return s.cssRules; } catch (e) { return null; } }).filter(Boolean);   // a sheet of another origin is shut: passed over
  for (const l of lists) each(l, r => { const t = r.cssText; if (t.replace(LT_COL, '').length !== t.length) frames.set(r.name, r); });   // only the animations that carry a colour
  const sel = s => ltSplit(s, ',').map(x => {
    if (x.includes('data-light')) return ''; if (!win) return x; if (LT_ROOT.test(x)) return ''; let i = x.indexOf('::'); if (i < 0) i = x.length; return x.slice(0, i) + at + x.slice(i); }).filter(Boolean).join(', ');
  const twin = r => {
    let out = ''; const ds = ltDecls(r.style), vars = ds.filter(d => d[0].startsWith('--')).map(([p, v]) => `${p}: ${ltValue(p, v)};`).join(' ');
    const roots = win ? ltSplit(r.selectorText, ',').filter(x => LT_ROOT.test(x)) : [];
    if (roots.length && vars) out += roots.map(x => `${x} :where(${win})`).join(', ') + ` { ${vars} }\n`;
    const own = sel(r.selectorText); if (!own) return out;
    const body = ds.map(([p, v]) => {
      if (LT_PROP.test(p) && !/^border.*(radius|width|style|collapse|spacing)$/.test(p)) return `${p}: ${ltValue(p, v)};`;
      if (/^animation/.test(p)) return `${p}: ${v.replace(/[\w-]+/g, n => frames.has(n) ? n + '-lt' : n)};`;   // every one, also «none» under reduced motion: it has to come after the renamed one, as in the dark
      return ''; }).filter(Boolean).join(' ');
    return body ? out + `${own} { ${body} }\n` : out;
  };
  const walk = rules => [...rules].map(r => r.selectorText ? twin(r) : r.type === CSSRule.MEDIA_RULE ? `@media ${r.conditionText} {\n${walk(r.cssRules)}}\n` : '').join('');
  let css = ''; for (const l of lists) css += walk(l);
  for (const [n, r] of frames) css += `@keyframes ${n}-lt { ${[...r.cssRules].map(k => `${k.keyText} { ${ltDecls(k.style).map(([p, v]) => `${p}: ${LT_PROP.test(p) ? ltValue(p, v) : v};`).join(' ')} }`).join(' ')} }\n`;
  const top = win ? `:root :where(${win})` : ':root';
  return css + `${top} { --hot: rgb(${LT_ACC}); --teal: rgb(${LT_ACC}); --red: ${LT_RED}; }\n` + (win ? `:where(${win}) { color: var(--ink); }\n` : '');   // the last: a window without a colour of its own has the page's letters, already counted for the dark
}
let ltEl = null;
function lightWindows(on, win) {
  if (!ltEl && on) { const css = ltTwins([...document.styleSheets], win); ltEl = document.createElement('style'); ltEl.id = 'lightCss'; ltEl.textContent = css; document.head.appendChild(ltEl); }
  if (ltEl) ltEl.disabled = !on;
}
