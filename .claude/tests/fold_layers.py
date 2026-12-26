# З13, Ш4: the layers over the code with folded blocks above (js/editor/fold.js). Every thing is measured against the row that shows the text of its line, found
# by that text on the screen, not by the arithmetic of the page. The same pass goes with nothing folded and with blocks folded above: the distances are equal.
#   layers — the frame of the function, the oval of the tree, the ovals and the window of an error, the completions, the line under a name (Cmd), the card of a
#            definition, the mark and the card of a revert, the line under the mouse, the letters of the screensaver, the view after an import;
#   jumps  — to a line in the hidden text, by every way there is: its block opens and the line is on screen.
#   python3 .claude/tests/fold_layers.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beacon_test; beacon_test.HL_OFF = False
from beacon_test import *

N = 12
SRC = ''.join(f'''export function f{i}(a: number) {{
  const s{i} = a + {i};
  function inner{i}(b: number) {{
    return b * {i};
  }}
  if (a > {i}) {{
    return inner{i}(s{i});
  }}
  const t{i} = inner{i}(a);
  return s{i} + t{i} + name{i};
}}
const name{i} = '{i}';
''' for i in range(40))
F = lambda i: N * i; FOLDS = [F(1), F(2), F(4) + 2]                                          # 9 + 9 + 1 lines hidden above f5
d = project({'a.ts': SRC.replace("name8 = '8'", "name8 = 'old'").replace("  return s3 + t3", "  return t3"), 'b.ts': 'const b = 1;\n'}, git=True); open(os.path.join(d, 'a.ts'), 'w').write(SRC)
ERR = "[8, 1, 11].map(i => { const l = 12 * i + 9, c = lineText(l - 1, ta.value).indexOf('inner') + 1; return { line: l, col: c, endLine: l, endCol: c + 5 + String(i).length, sev: 'error', code: '1', msg: 'wrong ' + i }; })"
HELP = """() => { window.line = i => ta.value.split('\\n')[i];
  window.rowEl = i => [...hl.children].find(e => e.textContent.trimEnd() === line(i)) || null;   // the row with the text of line i, or null: it is not painted
  window.box = e => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, r: r.right, b: r.bottom, m: (r.top + r.bottom) / 2 }; };
  window.once = l => ta.value.split('\\n').filter(x => x === l).length === 1;
  window.view = i => { edBody.scrollTop = [...hl.children].length ? rowOf(i) * LH - 220 : 0; draw(); };
  window.inView = i => { const e = rowEl(i), f = box(edBody); if (!e) return false; const r = box(e); return r.y >= f.y - 1 && r.b <= f.b + 1; };
  window.shut = () => { for (const i of %s) if (!foldAt(i)) foldToggle(i); }; }""" % FOLDS

srv = start(build(), d, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); wait(pg, "cur && cur.marks && cur.hunks && cur.hunks.length === 2", 'the change marks'); time.sleep(.6); js = pg.evaluate; js(HELP); LH = js('LH')
    fr = lambda n=3: js(FRAMES, n); folds = lambda: js("() => FOLD.list.map(b => b.a)")
    def caret(i, c=0): js("([i, c]) => { ta.focus(); ta.setSelectionRange(starts[i] + c, starts[i] + c); view(i); }", [i, c]); fr()
    def spot(i, word): return js("([i, w]) => { const e = rowEl(i); if (!e) return null; const r = box(e), x = r.x + 16 + colX(line(i), line(i).indexOf(w)); return [x + CHW * 1.5, r.m]; }", [i, word])
    def errs(): js("() => { cur.dg = { text: ta.value, mtime: 0, ts: " + ERR + ", lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"); fr()
    def shut(): js("() => { dgOff(); ta.focus(); ta.setSelectionRange(0, 0); shut(); draw(); }"); fr()
    dist = lambda sel, i, a='y', b='y': js("([s, i, a, b]) => { const e = document.querySelector(s), r = rowEl(i); return e && r && e.getClientRects().length ? Math.round((box(e)[a] - box(r)[b]) * 10) / 10 : [!!e, !!r]; }", [sel, i, a, b])

    def layers():                                                                            # name -> the distance of the thing from its row
        o = {}
        caret(F(8) + 5, 2); o['the frame: its top'] = dist('#rlBox', F(8)); o['the frame: its end'] = dist('#rlBox', F(8) + 11, 'b')
        caret(F(8) + 8, len('  const t8 = inner8(a);')); pg.mouse.move(5, 5); pg.keyboard.type(' inn'); waits(pg, "CMP.open && $('cmp') && $('cmp').classList.contains('on')", 'the completions'); fr()
        o['the completions'] = js("i => Math.round(box(document.getElementById('cmp')).y - box(hl.querySelector('.l.cur')).b)", 0); o['their line'] = js("caret()[0]"); pg.keyboard.press('Escape'); js("t => { ta.value = t; rescan(); cur.hist = []; marksNow(); draw(); }", SRC)
        caret(F(8) + 5, 2); x, y = spot(F(8) + 8, 'inner8'); pg.mouse.move(x, y); pg.keyboard.down('Meta'); pg.mouse.move(x + 1, y); fr(); o['the line under a name'] = dist('#jl', F(8) + 8, 'y', 'b'); o['its left end'] = js("([i, w]) => Math.round(box(jl).x - box(rowEl(i)).x - 16 - colX(line(i), line(i).indexOf(w)))", [F(8) + 8, 'inner8']); pg.keyboard.up('Meta'); fr()
        js("() => { window.__at = null; spotHover.push(window.__sp = a => { window.__at = a && [a.line, a.colAt()]; }); }"); pg.mouse.move(x, y); pg.mouse.move(x + 2, y); fr(); o['the place under the mouse'] = js("__at"); js("() => { spotHover.splice(spotHover.indexOf(__sp), 1); }")
        for name, away in [('the card of a definition', False), ('the same, its line out of view', True)]:
            caret(F(8) + 8, len('  const t8 = in')); away and js("() => { edBody.scrollTop = 0; draw(); }"); pg.keyboard.press('F12'); waits(pg, "!$('df').hidden", 'the card'); fr(); o[name] = dist('#df', F(8) + 8, 'y', 'b'); pg.keyboard.press('Escape'); fr()
        caret(F(8) + 5, 2); m = js("i => { const r = box(rowEl(i)); return [box(ta).x + 4, r.m]; }", F(8) + 11); pg.mouse.move(m[0] + 1, m[1]); fr(); o['the hand over a mark'] = js("ta.classList.contains('on-mark')"); pg.mouse.click(*m); fr()
        o['the card of a revert'] = js("document.getElementById('rv').hidden") or [dist('#rv', F(8) + 11, 'y', 'b'), js("document.getElementById('rvCode').querySelector('.new').textContent.slice(1)")]; pg.keyboard.press('Escape'); fr()
        if js("!document.getElementById('rv').hidden"): js("rvClose(true)")
        js("([a, b]) => { ta.focus(); ta.setSelectionRange(starts[a], starts[a]); view(b); }", [F(8) + 5, F(8) + 5]); fr()
        errs(); x, y = spot(F(8) + 8, 'inner8'); pg.mouse.move(5, 5); pg.mouse.move(x, y); pg.mouse.move(x + 2, y); waits(pg, "document.getElementById('dgPop')", 'the window of an error', 3); time.sleep(.3); o['the oval of an error'] = dist('.dg-ov', F(8) + 8, 'm', 'm'); o['its window'] = dist('#dgPop', F(8) + 8, 'y', 'b')
        js("dgOff()"); time.sleep(.25); pg.mouse.move(5, 5); js("dgShowAll()"); time.sleep(.9); o['the show: its ovals'] = js("i => { const q = [...document.querySelectorAll('#dgClip .dg-ov')].map(e => box(e).m), m = box(rowEl(i)).m; return Math.min(...q.map(y => Math.abs(y - m))) < 1; }", F(8) + 8); o['the show: the lines out of view'] = js("[...document.querySelectorAll('.dg-ph')].map(e => [e.classList.contains('far'), e.textContent.includes('стр. 105')]).filter(x => x[1])[0]"); js("dgOff()"); time.sleep(.25)
        js("() => { cur.dg = null; draw(); }"); caret(F(8) + 5, 2)
        js("fxLeave()"); o['the letters of the screensaver'] = js("""() => { const h = box(hero), bad = [], n = fx.away.ch.length; for (const q of fx.away.ch) { const l = line(q.ln) || '', e = rowEl(q.ln); if (l[q.at] !== q.c || once(l) && e && Math.abs(q.hy + h.y - box(e).m) > 1) bad.push([q.ln, q.at, q.c]); } return [n > 100, bad.length, bad[0]]; }"""); js("fxGone()"); fr()
        return o
    open_ = js("() => FOLD.list.length"); a = layers(); print('nothing folded:', a)
    check('nothing folded: every thing is by its row', open_ == 0 and all(isinstance(a[k], (int, float)) and abs(a[k]) < 30 for k in ('the frame: its top', 'the frame: its end', 'the completions', 'the line under a name', 'the card of a definition', 'the same, its line out of view', 'the oval of an error', 'its window')), a)
    shut(); check('three blocks are folded', folds() == FOLDS, folds()); b = layers()
    for k in a: check('blocks folded above: ' + k, a[k] == b[k] or isinstance(a[k], float) and isinstance(b[k], (int, float)) and abs(a[k] - b[k]) <= 1, [a[k], b[k]])
    check('and they are still folded', folds() == FOLDS, folds())

    # ---- folded and opened under a standing thing: the keys of the layers ----
    js("() => { foldOpen(0, Infinity); draw(); }"); caret(F(3) + 5, 2); fr(); js("i => { foldToggle(i); }", F(1)); fr(); check('folded above: the frame goes with its row', dist('#rlBox', F(3)) == a['the frame: its top'], dist('#rlBox', F(3)))
    js("() => { foldOpen(0, Infinity); draw(); }"); fr(); check('opened: too', dist('#rlBox', F(3)) == a['the frame: its top'], dist('#rlBox', F(3)))
    caret(F(3), 4); js("i => { foldToggle(i); }", F(3)); fr(); r = [dist('#rlBox', F(3)), dist('#rlBox', F(3) + 11, 'b')]; check('the frame of a folded function: its two rows', r == [a['the frame: its top'], a['the frame: its end']], r); js("() => { foldOpen(0, Infinity); draw(); }")
    errs(); js("m => { dgGo(cur.dg.ts[0]); }"); time.sleep(.2); js("i => { foldToggle(i); }", F(7) + 5); time.sleep(.3); check('the window of the chosen error goes with its row', dist('.dg-ov', F(8) + 8, 'm', 'm') == a['the oval of an error'], dist('.dg-ov', F(8) + 8, 'm', 'm'))
    js("dgOff()"); time.sleep(.2); js("() => { foldOpen(0, Infinity); draw(); }")

    # ---- the oval of the tree ----
    tree_open(pg); OV = "RL.oval && !RL.tm && !RL.raf"
    def oval(i): caret(F(i) + 5, 2); time.sleep(.3); waits(pg, OV, 'the oval', 3); fr(); return dist('#rcOval img', F(i), 'm', 'm')
    r0 = oval(6); shut(); r1 = oval(6); check('the oval of the tree is on the header of the function', isinstance(r0, (int, float)) and abs(r0) < 2 and abs(r0 - r1) <= 1, [r0, r1])
    caret(F(6) + 5, 2); time.sleep(.3); js("i => { foldToggle(i); }", F(5)); time.sleep(.3); fr(); r = dist('#rcOval img', F(6), 'm', 'm'); check('folded above: it goes with its row', r == r1 or isinstance(r, float) and abs(r - r1) <= 1, r)
    js("i => { view(i); rcHover(RP.list.findIndex(o => o.name === 'inner5')); }", F(5)); time.sleep(.4); fr(); r = js("[RP.list[RL.s].name, RL.oval]"); check('a function in the hidden text: no oval over another line', r == ['inner5', False], r); js("() => { rcHover(-1); foldOpen(0, Infinity); draw(); }")
    k = js("RP.list.findIndex(o => o.name === 'inner1')"); shut(); js("k => { const y = RP.y[k]; rpList.scrollTop = y - 60; }", k); time.sleep(.3)
    r = js("k => { const e = RP.rows[k]; if (!e) return null; const b = e.lastChild.getBoundingClientRect(); return [b.left + 4, (b.top + b.bottom) / 2]; }", k); pg.mouse.click(*r); fr(); check('a click on a hidden function in the tree opens and shows it', js("caret()[0]") == F(1) + 2 and js("i => inView(i)", F(1) + 2) and F(1) not in folds(), [js("caret()[0]"), folds()])

    # ---- an error in the hidden text ----
    pg.mouse.move(5, 5); shut(); errs(); js("i => view(i)", F(1)); js("dgShowAll()"); time.sleep(.9)
    r = js("i => { const m = box(rowEl(i)).m; return [...document.querySelectorAll('#dgClip .dg-ov')].filter(e => Math.abs(box(e).m - m) < 1).map(e => e.querySelector('s').textContent); }", F(1)); check('its oval is on the header, at the bracket', r == ['{'], r)
    check('and nothing folded opens by the show', folds() == FOLDS, folds()); r = js("() => { const e = [...document.querySelectorAll('.dg-ph')].find(e => e.textContent.includes('стр. 21')); if (!e) return null; const b = box(e.firstChild); return [b.x + 5, b.m]; }")
    if check('its phrase is in the show', r): pg.mouse.click(*r); time.sleep(.4); check('a click on the phrase opens the block, the window is by the line', F(1) not in folds() and js("i => inView(i)", F(1) + 8) and abs(dist('.dg-ov', F(1) + 8, 'm', 'm')) < 2, [folds(), dist('.dg-ov', F(1) + 8, 'm', 'm')])
    js("() => { dgOff(); cur.dg = null; draw(); }")

    # ---- jumps ----
    H = F(2) + 3
    def jump(name, act, i=H, at=None):
        shut(); js("() => { edBody.scrollTop = 1e6; draw(); }"); fr(); act(); time.sleep(.3); fr(); r = [js("caret()[0]"), js("i => inView(i)", i), folds()]; check('a jump to a hidden line: ' + name, r[:2] == [i, True] and F(2) not in r[2] and F(1) in r[2], r)
    jump('gotoLine', lambda: js("i => gotoLine(i + 1)", H)); jump('a message on the minimap', lambda: js("i => mapDgGo(i + 1, 5)", H))
    jump('a pinned header', lambda: js("i => { const s = document.createElement('div'); s.className = 'sl'; s.dataset.l = i + 1; stick.append(s); s.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true })); s.remove(); }", H))
    jump('a link of the commit window', lambda: js("i => { const a = document.createElement('a'); a.className = 'cmLink'; a.dataset.path = cur.path; a.dataset.line = i + 1; a.dataset.col = 5; cmOut.append(a); a.click(); a.remove(); }", H))
    jump('the search window', lambda: js("i => { pk.hits = [{ path: cur.path, line: i + 1, col: 4, n: 6, text: line(i), at: 4 }]; pk.sel = 0; return peekGo(); }", H))
    def pocket(): js("i => { pocketAdd(line(i), cur.path, i + 1); return pocketGo(pocket.cards.find(c => c.text === line(i)) || pocket.cards[0]); }", H)
    jump('a card of the pocket', pocket)
    def definition(): js("p => { df.defs = [{ path: cur.path, line: p + 1 }]; df.i = 0; df.name = 'inner2'; return dfGo(); }", F(2) + 2)
    jump('Enter in the card of a definition', definition, F(2) + 2)
    shut(); js("i => gotoLine(i + 1)", F(20)); fr(); r = js("i => Math.abs(box(rowEl(i)).y - box(edBody).y - edBody.clientHeight * .25)", F(20)); check('gotoLine below the blocks: the line at a quarter of the window, nothing opened', r < 2 and folds() == FOLDS, [r, folds()])

    # ---- the view after an import, a revert through a block ----
    for name, line, gone in [('above the blocks', 1, []), ('next to a folded one', F(1) + 2, [F(1)])]:
        js("t => { ta.value = t; rescan(); draw(); }", SRC); shut(); caret(F(10) + 5, 2); y0 = js("i => box(rowEl(i)).y", F(10)); js("l => diPut(ta.value, [{ line: l, col: 1, endLine: l, endCol: 1, text: \"import { q } from './q';\\n\" }])", line); fr()
        y1 = js("i => box(rowEl(i)).y", F(10) + 1); check('an import ' + name + ' leaves the lines in view where they were', abs(y1 - y0) < 1 and [x - 1 for x in folds()] == [x for x in FOLDS if x not in gone] and js("caret()") == [F(10) + 6, 2], [y1 - y0, folds(), js("caret()")])
    # an import over the view, a folded block it touches: one above the top, one below it, one in view. The top row stays; nothing folded: the scroll goes by the added lines
    TWO = "([l, m]) => diPut(ta.value, [l, m].filter(x => x).map(x => ({ line: x, col: 1, endLine: x, endCol: 1, text: \"import { q } from './q';\\n\" })))"
    for name, shutAt, lines, by in [('nothing folded', [], [1, 0], 1), ('nothing folded, below the top', [], [F(20) + 1, 0], 0), ('a block opened below the top', [F(12)], [1, F(12) + 11], None), ('one opened above it, one below', [F(1), F(12)], [F(1) + 2, F(12) + 11], None)]:
        js("t => { ta.value = t; rescan(); foldOpen(0, Infinity); draw(); }", SRC); js("l => { for (const i of l) foldToggle(i); }", shutAt); js("i => { ta.focus(); ta.setSelectionRange(starts[i], starts[i]); edBody.scrollTop = rowOf(i) * LH + 5; draw(); }", F(10)); fr()
        y0, t0, n0 = js("i => box(rowEl(i)).y", F(10) + 1), js("edBody.scrollTop"), len(folds()); js(TWO, lines); fr(); up = sum(1 for x in lines if 0 < x <= F(10)); y1 = js("i => rowEl(i) && box(rowEl(i)).y", F(10) + 1 + (up if by is None else by))
        r = [y0, y1, js("edBody.scrollTop") - t0, folds()]
        check('an import, ' + name + ': the row at the top stays', y1 is not None and (by is None and len(folds()) < n0 or by is not None and abs(r[2] - by * LH) < 1) and abs(y1 - y0) < 1, r)
    # a drag that comes over the code and goes away without a drop: everything is drawn by the opened text
    js("t => { ta.value = t; rescan(); foldOpen(0, Infinity); draw(); }", SRC); shut(); caret(F(3) + 5, 2); js("() => { ta.blur(); ta.dispatchEvent(new DragEvent('dragenter', { bubbles: true })); ta.dispatchEvent(new DragEvent('dragleave', { bubbles: true })); }"); fr()
    r = [folds(), dist('#rlBox', F(3)), js("document.querySelectorAll('#hl .fold-n, #foldCol .shut').length"), js("[...hl.children].every((e, k) => e.textContent.trimEnd() === line(hlTop + k))")]
    check('a drag without a drop: all is opened and drawn', r == [[], a['the frame: its top'], 0, True], r)
    js("t => { ta.value = t; rescan(); marksNow(); draw(); }", SRC); js("() => { foldOpen(0, Infinity); draw(); }"); js("i => { foldToggle(i); view(i); }", F(3)); fr()
    js("() => rvOpen(cur.hunks[0])"); fr(); r = dist('#rv', F(3), 'y', 'b'); js("rvGo()"); time.sleep(.9); q = js("i => [line(i), inView(i)]", F(3) + 9); check('a change in the hidden text: the card is by the header, the revert opens the block', isinstance(r, (int, float)) and abs(r) < 30 and q == ['  return t3 + name3;', True] and not folds(), [r, q, folds()])
    check('nothing in the console', not pg.errs, pg.errs[:3])
stop(srv); done('fold_layers')
