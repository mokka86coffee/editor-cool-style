'use strict';
// ---- the windows of a light scene (SC().light). The windows are written for a dark ground, like the whole page; the layers of the main screen are inverted by a filter (own.css),
// a window is not: a filter over a big scrolled box costs a repaint of it all. In its place every rule that gives a window a colour gets a light twin, once, when the theme comes on:
// the same selector (it only matches inside LT_WIN), the same order, the colours turned by ltText / ltBack. The twins stand in one sheet, #lightCss, off in the other themes and not made before
// the first light one; each light scene has a text of its own, made once. So a new window needs its name in LT_WIN (and in the list of own.css) and no colours of its own. git.html loads this file too: there the whole page is a window ----
const LT_WIN = '#cm, #gitView, #ses, #wPop, #wPos, #peek, #df, #rv, #pal, #oc, #pocket, #cmp, #uiErr, #fpsMeter, #rq';
// every light scene by its name (html[data-scene]): all the colours that are its own, here and nowhere else. SC().light is its row (dust.js), git.html takes it by the name.
// On the screen as written here, but for those of css marked «before»: they stand in the layers own.css inverts, so they are the colours before the inversion
//   acc   the accent, a triplet          red   an error, another red          tint   what near black turns into, as parts of white: the paper of the windows          shade   their shadow
//   grid  the dots behind the git screen          oc   the ring of files (octo.js): a plain file, the way up          ink   not given: ink() of stage.js inverts the colour of a line; given («r,g,b»): every line is drawn in it
//   css   the variables --lt-… of own.css, set on html while the scene is on
const LIGHTS = {
  dust: {
    acc: [190, 72, 45], red: '#c4123c', tint: [.985, .985, .955], shade: [40, 48, 50], grid: '60,80,85', oc: { file: '120,134,140', up: '40,48,50' },
    css: {
      paper: '#dfe3e2', veil: '232,235,234', 'veil-far': '226,230,229',                     // the ground of the main screen; the veil under a window without a box, its middle and its edge
      card: '238,241,239', line: '60,72,75', note: '#4a5a60', old: '#1c7a70',              // #cmp and its edge; the meter of frames; the lines that were (#rv)
      full: '#141716', pin: '#1c201f', 'pin-on': '#262b2a', rule: '79,209,197',             // before: the paper under the code over the whole window; the pinned headers, under the mouse, the line under them
      num: '150,190,210', strip: '#aab5b8', term: '#8a9294', cmd: '#c4cccd',                // before: the small numbers of the ruler; the bottom line; the terminal, its commands
    },
  },
  origami: {
    acc: [176, 64, 42], red: '#c4123c', tint: [.93, .885, .835], shade: [58, 44, 34], grid: '110,90,74', oc: { file: '140,122,108', up: '50,40,34' }, ink: '75,64,56',
    css: {
      paper: '#e8ddd0', veil: '240,231,220', 'veil-far': '234,223,210',
      card: '243,235,225', line: '78,62,50', note: '#5c4d42', old: '#1c7a70',
      full: '#20180e', pin: '#2b2115', 'pin-on': '#362a1c', rule: '255,146,124',
      num: '190,165,140', strip: '#c6bbb3', term: '#99908a', cmd: '#b5b0ad',
    },
  },
};
let LT = null;                                                                             // the row of the light scene that is on, or was the last
const LT_PROP = /^(--|color$|background|border|outline|box-shadow$|text-shadow$|fill$|stroke$|caret-color$|scrollbar-color$|text-decoration)/;
const LT_SYN = /^--s([xkfdptqvsnczo]|b\d)$/;                                               // the palette of the code (syntax.css)
const ltY = c => .213 * c[0] + .715 * c[1] + .072 * c[2], ltFit = v => Math.round(Math.min(255, Math.max(0, v)));
// what the filter of own.css makes of a colour: brightness(k) invert(1) hue-rotate(180deg)
function ltTurn(c, k) { const i = c.map(v => 255 - Math.min(255, v * k)), y = 2 * ltY(i); return i.map(v => ltFit(y - v)); }
const ltTeal = c => c[1] > 200 && c[2] > 190 && c[0] < 155 && c[1] - c[0] > 100, ltHot = c => c[0] > 239 && c[1] > 109 && c[1] < 181 && c[2] < 112;
const ltDot = c => ['255,95,87', '254,188,46', '40,200,64'].includes(c.join());            // the three lights of a title bar stay
function ltText(c) {                                                                       // letters: dark ink, the pale hints not paler than a middle grey
  if (ltTeal(c) || ltHot(c)) return LT.acc;
  const o = ltTurn(c, 1.3); if (ltY(c) < 45) return ltBack(c);
  const y = ltY(o), k = y > 95 ? (95 + (y - 95) * .4) / y : 1; return o.map(v => ltFit((18 + v * .93) * k));
}
function ltBack(c) {                                                                       // grounds and lines: near black is paper, a tone keeps its hue
  if (ltDot(c)) return c; if (ltTeal(c) || ltHot(c)) return LT.acc;
  const o = ltTurn(c, 1); return ltY(c) < 45 ? o.map((v, i) => ltFit(v * LT.tint[i])) : o;
}
function ltColour(prop, c, a) {
  if (LT_SYN.test(prop)) return [ltTurn(c, 1.3), a];                                        // to the letter what the editor shows
  if (prop === 'box-shadow') return ltY(c) < 45 ? [LT.shade, a * .28] : ltY(c) > 230 ? [c, a] : [ltBack(c), a * .5];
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
  return css + `${top} { --hot: rgb(${LT.acc}); --teal: rgb(${LT.acc}); --red: ${LT.red}; }\n` + (win ? `:where(${win}) { color: var(--ink); }\n` : '');   // the last: a window without a colour of its own has the page's letters, already counted for the dark
}
let ltEl = null, ltOn = null; const ltCss = new Map();                                      // the sheet; the row its text is of; row -> text
function lightWindows(row, win) {                                                          // row: of LIGHTS, or nothing for a dark scene
  const st = document.documentElement.style; if (LT) for (const k in LT.css) st.removeProperty('--lt-' + k);
  if (row) {
    LT = row; for (const k in row.css) st.setProperty('--lt-' + k, row.css[k]);
    if (!ltCss.has(row)) ltCss.set(row, ltTwins([...document.styleSheets].filter(s => !ltEl || s.ownerNode !== ltEl), win));   // not from the twins of another light scene
    if (!ltEl) { ltEl = document.createElement('style'); ltEl.id = 'lightCss'; document.head.appendChild(ltEl); }
    if (ltOn !== row) { ltEl.textContent = ltCss.get(row); ltOn = row; }
  }
  if (ltEl) ltEl.disabled = !row;
}
