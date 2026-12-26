# З13, Ш3: the rows on screen with folded blocks (draw, the ruler, reveal, the pinned headers in js/editor/view.js; brackets.js; the frame and the click of
# scene/minimap.js). A block is folded by a call of foldToggle(line from 0): there is no button yet.
#   rows    — at every place of the scroll the rows follow one another with no gap, each is the row of the text box, coloured as the same line of the open file;
#   numbers — each number of the ruler is the real one of its row, the header and the row after the block always have theirs, a long tick never stands at another's number;
#   also    — reveal, the pinned headers, a pair of brackets through a block, the minimap, one draw for folding and one for opening, nothing left after opening.
#   python3 .claude/tests/fold_rows.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'''export function f{i}(a: number) {{
  const s = `text {i}
    ${{a}} still the text // {'x' * (i % 40)}
  `;
  /* a comment
     of two lines {i} */
  if (a > {i}) {{
    return [s, "{i}"];
  }}
  return a + {i};
}}
''' for i in range(60)) + 'const last = 1;'                                                  # 11 lines each: f(i) starts at line 11 * i, 661 lines
F = lambda i: 11 * i
CODE = "const code = e => e.innerHTML.replace(/<i><\\/i>/g, '').replace(/<em class=.fold-n[^>]*><\\/em>/g, '').replace(/ bm\\b/g, ''); "
REF = "async () => { " + CODE + """const out = {}; for (let y = 0; y <= nLines * LH; y += 16 * LH) { edBody.scrollTop = y; draw(); [...hl.children].forEach((e, i) => { out[hlTop + i] = code(e); }); } return window.__ref = out, Object.keys(out).length; }"""
# what is wrong on the screen now. NAT: the lines of the box; the rows are found by their place on the screen, not by hlTop
LOOK = "() => { " + CODE + """const bad = [], NAT = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').get.call(ta).split('\\n'), DOC = ta.value.split('\\n');
  const hid = new Set(), forced = new Set(); for (const b of FOLD.list) { for (let i = 1; i <= b.n; i++) hid.add(b.a + i); forced.add(b.a).add(b.a + b.n + 1); }
  const lines = DOC.map((_, i) => i).filter(i => !hid.has(i)), T = edIn.getBoundingClientRect().top + hl.offsetTop, k = [...hl.children], top = edBody.scrollTop, r0 = Math.round((k[0].getBoundingClientRect().top - T) / LH);
  const need = [Math.floor(top / LH), Math.min(lines.length, Math.ceil((top + edBody.clientHeight) / LH))];
  if (r0 > need[0] || r0 + k.length < need[1]) bad.push(['painted', r0, r0 + k.length, 'needed', need]); if (r0 + k.length > lines.length) bad.push('rows past the end');
  k.forEach((e, j) => { const r = r0 + j, i = lines[r]; if (Math.abs(e.getBoundingClientRect().top - T - r * LH) > .6) bad.push(['place', r]);
    if (e.textContent.trimEnd() !== (NAT[r] || '').trimEnd() || NAT[r] !== DOC[i]) bad.push(['text', r, i, e.textContent.slice(0, 30)]); if (window.__ref && __ref[i] !== code(e)) bad.push(['colour', i, code(e).slice(0, 80)]);
    if (e.classList.contains('cur') !== (i === caret()[0])) bad.push(['the caret line', i]); });
  const ls = document.querySelector('#nums .rs'), a0 = +ls.style.getPropertyValue('--a0'), c = +ls.style.getPropertyValue('--c'), p = +ls.style.getPropertyValue('--p') || 0, fd = ls.classList.contains('fd');
  if (c !== lines.indexOf(caret()[0])) bad.push(['the ruler at the caret', c]);
  const s = [...ls.children].map(e => e.textContent.split('\\n')), pool = new Map([...document.querySelectorAll('#nums .n')].filter(e => e.style.display !== 'none').map(e => [Math.round((e.getBoundingClientRect().top - T) / LH), e]));
  for (let r = need[0]; r < need[1]; r++) { const n = lines[r] + 1, near = Math.abs(r - c) <= 7, e = pool.get(r); if (near !== !!e) { bad.push(['the bend', r]); continue; }
    const got = near ? e.textContent : (s[0][r - a0] || '') + (s[1][r - a0] || ''), want = n % 5 === 0 || forced.has(n - 1) || r === c ? String(n) : ''; if (got !== want) bad.push(['number', r, got, want]);
    if (near ? e.classList.contains('m10') !== !(n % 10) || e.classList.contains('m5') !== !!(n % 10 && !(n % 5)) : !fd && (r + 1 + p - n) % 10) bad.push(['tick', r, n]); }
  return bad.slice(0, 5); }"""
MAP = """() => { const hid = new Set(); for (const b of FOLD.list) for (let i = 1; i <= b.n; i++) hid.add(b.a + i); const lines = []; for (let i = 0; i < nLines; i++) if (!hid.has(i)) lines.push(i);
  const top = edBody.scrollTop / LH, end = Math.min(lines.length - 1, Math.ceil(top + edBody.clientHeight / LH) - 1), m = mapCv.getBoundingClientRect(), b = mapBox.getBoundingClientRect();
  const y = l => MAP_PAD + l * mmap.pitch, w = [y(lines[Math.floor(top)] + top % 1), Math.min(mmap.H, y(lines[end] + 1))]; return [b.top - m.top, b.bottom - m.top, ...w]; }"""
FOLD_AT = "l => { for (const i of l) if (!foldToggle(i)) throw new Error('no block at ' + i); }"

d = project({'a.ts': SRC, 'b.ts': 'const b = 1;\n' * 90}, git=True); srv = start(build(), d, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); wait(pg, "mmap.shown && mmap.len", 'the minimap'); time.sleep(.8); pg.focus('#ta'); pg.evaluate(WRAP)
    fr = lambda n=3: pg.evaluate(FRAMES, n); js = pg.evaluate; LH = js("LH"); bh = js("edBody.clientHeight")
    def caret(i, c=0): js("([i, c]) => { ta.focus(); ta.setSelectionRange(starts[i] + c, starts[i] + c); draw(); }", [i, c])
    def at(y): js("y => { edBody.scrollTop = y; }", y); fr(); return js(LOOK)
    def places(name, ys):
        bad = [(y, r) for y in ys if (r := at(y))]; check(name, not bad, bad[:2])
    def draws(f): fr(); js("() => { __d.length = 0; }"); f(); fr(6); return js("__d")
    HTML = "() => [hl.innerHTML, nums.innerHTML.replace(/ --p: 0;/, ''), edIn.style.height, hl.style.transform, mapBox.style.cssText, document.getElementById('stick').innerHTML]"
    ALL = lambda: [n * LH + o for n in range(0, 700, 13) for o in (0, LH - 1)] + [1e6, 0]

    # ---- nothing folded ----
    caret(3); check('the open file: all its lines are read', js(REF) == 661); places('nothing folded', ALL())
    js("() => { edBody.scrollTop = 0; draw(); }"); fr(); was = js(HTML)

    # ---- the rows and the numbers ----
    r = draws(lambda: js(FOLD_AT, [F(1)])); check('folding: one draw', r == ['now'], r); r = js(LOOK); check('one block: the rows and the numbers', not r, r)
    r = draws(lambda: js(FOLD_AT, [F(1)])); check('opening: one draw', r == ['now'], r); fr(); time.sleep(.4); now = js(HTML); check('opened: the screen is what it was', now == was, [i for i, (x, y) in enumerate(zip(was, now)) if x != y])
    js(FOLD_AT, [0, F(1), F(3) + 6, F(30), F(31), F(59)]); places('six blocks, also at the start and the end of the file', ALL())
    r = at(1e6); q = js("() => { const e = hl.lastElementChild, r = e.getBoundingClientRect(), f = edBody.getBoundingClientRect(); return [e.textContent.trim(), r.top >= f.top && r.bottom <= f.bottom, edBody.scrollTop <= nRows() * LH]; }")
    check('scrolled to the end: the last line of the file is on screen', not r and q == ['const last = 1;', True, True], [r, q])
    caret(F(31), 2); js("() => { reveal(); draw(); }"); fr(); r = js(LOOK); check('the bend of the ruler over folded blocks', not r, r)
    at(32 * LH); r = js("""async f => { const fr = eval('(' + f + ')'); let n = 0, steps = 0; const mo = new MutationObserver(l => { n += l.length; }); mo.observe(hl, { childList: true, subtree: true, characterData: true });
      for (let i = 0; i < 32; i++) { edBody.scrollTop += LH; await fr(2); if (n) steps++; n = 0; } mo.disconnect(); return steps; }""", FRAMES); check('32 steps of one row change #hl at 2–4 of them', 2 <= r <= 4, r)

    # ---- the keys ----
    caret(F(1), 3); seen = []
    for k in ['ArrowDown'] * 3 + ['ArrowUp'] * 3: pg.keyboard.press(k); fr(); seen.append(js("caret()[0]")); seen += js(LOOK)
    check('the arrows go over the block', seen == [F(2) - 1, F(2), F(2) + 1, F(2), F(2) - 1, F(1)], seen)
    js("() => { window.__ref = null; }"); caret(F(2), 3); bad = []                               # the colours of the changed lines are not those of the reference
    for k in ['x', 'Backspace', 'Home', 'Enter', 'Enter', 'Backspace', 'Meta+z', 'Meta+Shift+z', 'Meta+z']: pg.keyboard.press(k); fr(); bad += [(k, x) for x in js(LOOK)]
    check('typing between the blocks', not bad and js("FOLD.list.length") == 6, [bad[:3], js("FOLD.list.length")])
    js("t => { ta.value = t; rescan(); marksNow(); draw(); }", SRC); n = js("FOLD.list.length"); check('the blocks are there for the next checks', n == 6, n)
    open_file(pg, 'b.ts'); fr(); r = js(LOOK); open_file(pg, 'a.ts'); fr(); r2 = js(LOOK); check('another tab and back', not r and not r2 and js("FOLD.list.length") == 6, [r, r2])

    # ---- reveal, the pinned headers ----
    js("() => { edBody.scrollTop = 0; draw(); }"); r = draws(lambda: js("i => { ta.setSelectionRange(starts[i] + 2, starts[i] + 2); reveal(); draw(); }", F(30) + 4))
    q = js("() => { const r = hl.querySelector('.l.cur').getBoundingClientRect(), f = edBody.getBoundingClientRect(); return [caret()[0], r.top >= f.top && r.bottom <= f.top + f.height * .75, FOLD.list.map(b => b.a)]; }")
    check('reveal of a hidden line opens its block and shows it', q == [F(30) + 4, True, [0, F(1), F(3) + 6, F(31), F(59)]] and not js(LOOK) and r[0] == 'now' and len(r) <= 2, [q, r, js(LOOK)])
    bad = []
    for i in (F(8) + 2, F(20) + 7, F(40) + 7):
        js("i => { edBody.scrollTop = rowOf(i) * LH; }", i); fr(); g = js("[...document.querySelectorAll('#stick .sl')].map(e => [+e.dataset.l - 1, e.textContent.includes(ta.value.split('\\n')[e.dataset.l - 1].trim())])")
        if not g or g[0] != [i - i % 11, True]: bad.append((i, g))
    check('the pinned header is the one of the block on top', not bad, bad)

    # ---- the pair of brackets ----
    BM = "() => [...hl.querySelectorAll('.bm')].map(e => { const l = e.closest('.l'); return [lineOf(Math.round((l.getBoundingClientRect().top - edIn.getBoundingClientRect().top - hl.offsetTop) / LH)), e.textContent]; })"
    js("i => { edBody.scrollTop = (rowOf(i) - 5) * LH; }", F(31)); caret(F(31), len('export function f31(a: number) {')); fr(); r = js(BM); check('a pair through a block is lit at its lines', r == [[F(31), '{'], [F(32) - 1, '}']], r)
    caret(F(32) - 1, 1); fr(); r = js(BM); check('and from the closing one', r == [[F(31), '{'], [F(32) - 1, '}']], r)
    caret(0, 2); js(FOLD_AT, [F(5) + 6]); js("i => { edBody.scrollTop = 0; }", 0); caret(F(5) + 6, len('  if (a > 5) {')); fr(); r = js(BM); check('a pair of an inner block', r == [[F(5) + 6, '{'], [F(5) + 8, '}']], r)

    # ---- the minimap ----
    bad = []
    for y in (0, LH * 9 + 5, LH * 60, LH * 333 + 7, 1e6, 0):
        js("y => { edBody.scrollTop = y; }", y); fr(); g = js(MAP)
        if abs(g[0] - g[2]) > 1 or y < 1e6 and abs(g[1] - g[3]) > 1: bad.append((y, g))
    check('the frame of the minimap covers the lines on screen', not bad, bad)
    box = js("() => { const r = mapCv.getBoundingClientRect(); return [r.left + 20, r.top]; }"); bad = []
    for i in (F(10) + 3, F(25), F(32) + 5, F(45) + 2):
        pg.mouse.click(box[0], box[1] + js("i => mapY(i)", i)); fr(); g = js("lineOf(Math.floor((edBody.scrollTop + mmap.H / 2) / LH))")
        if abs(g - i) > 1.01 / js("Math.min(1, mmap.pitch)") + 1: bad.append((i, g))
    pg.mouse.click(box[0], box[1] + js("i => mapY(i)", F(31) + 5)); fr(); g = js("lineOf(Math.floor((edBody.scrollTop + mmap.H / 2) / LH))")
    check('a click on the minimap brings the clicked line to the middle; a hidden one brings its header', not bad and abs(g - F(31)) <= 3, [bad, g])

    # ---- one draw, also where the scroll is cut by the end of the file; all opened ----
    js("() => { foldOpen(0, Infinity); draw(); }"); js("() => { edBody.scrollTop = 1e6; }"); caret(F(57)); js("() => { edBody.scrollTop = 1e6; }")
    a = draws(lambda: js(FOLD_AT, [F(58)])); q = js(LOOK); b = draws(lambda: js(FOLD_AT, [F(58)])); check('at the end of the file: one draw each', len(a) == len(b) == 1 and not q and not js(LOOK), [a, b, q])
    js(FOLD_AT, [F(1)]); js("() => { edBody.scrollTop = 0; }"); fr(); r = draws(lambda: js("() => { foldOpen(starts[14], starts[14]); }")); fr(); q = js(LOOK); print('opened with no draw() of the caller:', r)
    caret(3); js(REF); js("() => { edBody.scrollTop = 0; draw(); }"); fr(); time.sleep(.4); now = js(HTML); check('all opened: the screen is what it was at the start', now == was, [i for i, (x, y) in enumerate(zip(was, now)) if x != y]); places('all opened: the rows', [0, 900, 5000, 1e6])
    check('no errors on the page', not pg.errs, pg.errs[:3])
stop(srv); done('fold_rows')
