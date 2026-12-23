# Р07: histRecord finds the changed stretch without walking the file from its start, and the history stays the same record by record.
#   python3 .claude/tests/hist_record.py
# OLD is the body of histRecord as it was before Р07, word for word; cur, ta, selWas and performance come to it as arguments, so it works on
# a copy of the file's state. Every record of the page is made twice, by the page and by OLD, and the two states are compared.
import json
from beacon_test import *

OLD = r"""
  const d = cur; if (!d) return; const a = d.last == null ? d.text : d.last, b = ta.value; if (a === b) return;
  let p = 0, ea = a.length, eb = b.length; const m = Math.min(ea, eb);
  while (p < m && a.charCodeAt(p) === b.charCodeAt(p)) p++;
  while (ea > p && eb > p && a.charCodeAt(ea - 1) === b.charCodeAt(eb - 1)) { ea--; eb--; }
  const op = { p, del: a.slice(p, ea), ins: b.slice(p, eb), s0: selWas || [ea, ea], s1: [ta.selectionStart, ta.selectionEnd], t: performance.now() }, last = d.hist[d.hist.length - 1];
  selWas = null; d.last = b; d.redo.length = 0;
  if (last && !last.lock && op.t - last.t < 900) {                                         // a run of typing, or of backspaces, is one step
    if (!op.del && !last.del && op.ins.length === 1 && op.ins !== '\n' && op.p === last.p + last.ins.length && !(/\s/.test(last.ins.slice(-1)) && /\S/.test(op.ins))) { last.ins += op.ins; last.s1 = op.s1; last.t = op.t; return; }
    if (!op.ins && !last.ins && op.del.length === 1 && op.p + 1 === last.p) { last.del = op.del + last.del; last.p = op.p; last.s1 = op.s1; last.t = op.t; return; }
  }
  d.hist.push(op); if (d.hist.length > 800) d.hist.shift();
"""
# The clock inside a record is the test's own: 100 ms between records, every seventh one 1000 ms (a new step), so runs do not depend on the machine.
# __mode 'both': the page's function records, OLD records on a copy, the states must be equal. 'old': OLD alone keeps the history of the page.
SETUP = """old => { const real = histRecord, oldHist = window.__oldHist = new Function('cur', 'ta', 'selWas', 'performance', old);
  const J = d => JSON.stringify([d.hist, d.redo, d.last]), copy = d => ({ text: d.text, last: d.last, hist: structuredClone(d.hist), redo: structuredClone(d.redo) });
  window.__real = real; window.__mode = 'both'; window.__made = 0; window.__bad = []; window.__clock = 0; window.__recs = 0;
  histRecord = function () {
    if (!cur || (cur.last == null ? cur.text : cur.last) === ta.value) return real();
    __recs++; __clock += __recs % 7 ? 100 : 1000; const t = __clock, sw = selWas, box = { value: ta.value, selectionStart: ta.selectionStart, selectionEnd: ta.selectionEnd };
    if (__mode === 'old') { oldHist(cur, box, sw, { now: () => t }); selWas = null; return; }
    const c = copy(cur), before = c.last; oldHist(c, box, sw, { now: () => t });
    performance.now = () => t; try { real(); } finally { delete performance.now; }
    __made++; if (J(c) !== J(cur) || selWas !== null) __bad.push([c.hist.at(-1), cur.hist.at(-1), (before || '').length]);
  };
  window.__reset = (text, at) => { ta.value = text; cur.last = text; cur.hist = []; cur.redo = []; selWas = null; __recs = 0; __clock = 0; ta.focus(); ta.setSelectionRange(at, at); ta.dispatchEvent(new Event('input')); };
  window.__now = () => [ta.value, ta.selectionStart, ta.selectionEnd, cur.hist.length, cur.redo.length]; }"""
# 300 edits by a generator with a fixed seed: small and large, at the caret and away from it, with the selection known and not known, among equal lines
RANDOM = """seed => { let s = seed; const rnd = n => { s = (Math.imul(s, 1103515245) + 12345) >>> 0; return (s >>> 8) % n; };
  const bits = ['a', 'x', '\\n', ' ', 'same line\\n', 'same line\\nsame line\\n', 'слово', '😀', '\\uD83D', 'aaaa', 'б', 'tail', '\\t', '}\\n'];
  const at = L => [() => 0, () => L, () => rnd(L + 1), () => Math.min(L, 4096 * rnd(4) + rnd(3)), () => L >> 1, () => Math.min(L, ta.selectionEnd)][rnd(6)]();
  let undone = 0; for (let i = 0; i < 300; i++) {
    if (rnd(6) === 0) { histStep(rnd(3) ? -1 : 1); undone++; continue; }
    const v = ta.value, p = at(v.length), del = [0, 0, 0, 1, 1, 10, 25, rnd(400)][rnd(8)], q = Math.min(v.length, p + del), ins = rnd(3) ? bits[rnd(bits.length)].repeat(rnd(12) ? 1 : 200) : del ? '' : v.slice(p, p + 10);
    selWas = [null, [p, q], [q, q]][rnd(3)]; ta.setRangeText(ins, p, q, ['end', 'start', 'select'][rnd(3)]); ta.dispatchEvent(new Event('input')); }
  const d = cur; let n = 0; const end = ta.value; while (d.hist.length) { histStep(-1); n++; } const first = ta.value; while (d.redo.length) histStep(1);
  return { undone, n, first, back: ta.value === end }; }"""
# one record of a typed character: how many string operations it takes (the work is seen, not the clock), and its time in ms, the median of 41 runs
COST = """([lines, where]) => { const base = Array.from({ length: lines }, (_, i) => '  const value' + String(i).padStart(4, '0') + ' = compute(' + String(i).padStart(4, '0') + ');  // note\\n').join('');
  const at = where === 'start' ? 0 : where === 'end' ? base.length : base.length >> 1; cur.last = base; ta.value = base.slice(0, at) + 'Z' + base.slice(at); ta.setSelectionRange(at + 1, at + 1); void ta.value;
  const P = String.prototype, cc = P.charCodeAt, sl = P.slice, one = () => { cur.last = base; cur.hist = []; selWas = [at, at]; __real(); return cur.hist[0]; };
  let n = 0; P.charCodeAt = function (i) { n++; return cc.call(this, i); }; P.slice = function (a, b) { n++; return sl.call(this, a, b); }; let op; try { op = one(); } finally { P.charCodeAt = cc; P.slice = sl; }
  const ts = []; for (let r = 0; r < 41; r++) { const k = 10, t0 = performance.now(); for (let i = 0; i < k; i++) one(); ts.push((performance.now() - t0) / k); }
  return { ops: n, ms: ts.sort((a, b) => a - b)[20], ok: op.p === at && op.ins === 'Z' && !op.del }; }"""

SAME = 'same line\n' * 900
TEXT = 'first line\n' + SAME + 'middle — середина\n' + SAME + 'last line'
MID = TEXT.index('middle')
def sel(pg, a, b=None): pg.evaluate("([a, b]) => { ta.focus(); ta.setSelectionRange(a, b); }", [a, a if b is None else b])
def script(pg, cdp):
    """The same actions with real keys, 20 steps of undo and 20 of redo; returns the state after each step."""
    out = []; snap = lambda: out.append(pg.evaluate("__now()")); kb = pg.keyboard
    pg.evaluate("([t, a]) => __reset(t, a)", [TEXT, 0])
    def do(f, *a): f(*a); snap()
    sel(pg, 0); do(kb.type, 'ab c'); sel(pg, MID); do(kb.type, 'q'); sel(pg, len(text(pg))); do(kb.type, 'end')                # a character: start, middle, end
    do(kb.press, 'Backspace'); do(kb.press, 'Backspace')
    sel(pg, 11 + 10 * 50); do(kb.insert_text, 'same line\nsame line\n'); do(kb.insert_text, 'one\ntwo\nthree\n')               # several lines, equal to those around
    sel(pg, 11 + 10 * 70, 11 + 10 * 73); do(kb.press, 'Backspace'); sel(pg, 200, 260); do(kb.insert_text, 'put instead')       # a selection: deleted, replaced
    sel(pg, 300, 310); do(kb.insert_text, pg.evaluate("ta.value.slice(300, 310)") + '!')                                       # replaced by nearly the same text
    sel(pg, MID); [do(cdp.send, 'Input.imeSetComposition', {'text': t, 'selectionStart': len(t), 'selectionEnd': len(t)}) for t in ('に', 'にほ', '日本')]
    do(cdp.send, 'Input.insertText', {'text': '日本語'})
    sel(pg, 11 + 10 * 30); do(kb.press, 'Enter'); do(kb.press, 'Delete')
    for i in range(14): sel(pg, 11 + 10 * (100 + 7 * i)); do(kb.insert_text, 'same line\n' if i % 2 else 's')                  # equal lines again
    typed = len(out)
    for d in (-1, 1): [do(pg.evaluate, "d => histStep(d)", d) for _ in range(20)]
    return out, typed

FILES = {'a.txt': TEXT}
BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.txt'); pg.evaluate(SETUP, OLD); cdp = pg.context.new_cdp_session(pg)

    new, typed = script(pg, cdp); made, bad = pg.evaluate("[__made, __bad]")
    check('keys: every record is the one the old function makes', made >= 30 and not bad, [made, bad[:1]])
    pg.evaluate("__mode = 'old'"); was, _ = script(pg, cdp); pg.evaluate("__mode = 'both'")
    diff = [i for i, (a, b) in enumerate(zip(new, was)) if a != b]
    check('keys, then 20 undo and 20 redo: text, caret and number of steps after each are those of the old function', len(new) == len(was) and not diff, [len(new), diff[:5]])
    steps = new[typed:]; check('the 20 undo and 20 redo were real steps, and redo came back', len({s[0] for s in steps[:20]}) == 20 and steps[19][3:] == [new[typed - 1][3] - 20, 20] and steps[-1][0] == new[typed - 1][0], [s[3:] for s in steps[:3]])

    pg.evaluate("([t]) => { __reset(t, 0); __made = 0; __bad = []; }", [TEXT]); r = pg.evaluate(RANDOM, 20261223); made, bad = pg.evaluate("[__made, __bad]")
    check('300 random edits: every record is the one the old function makes', made > 200 and not bad, [made, len(bad), bad[:1]])
    check('300 random edits: undo to the start gives the first text, redo gives the last', r['first'] == TEXT and r['back'] and r['n'] > 100, [r['n'], r['back']])

    for where in ('end', 'middle', 'start'):
        c = {n: pg.evaluate(COST, [n, where]) for n in (500, 1200, 4900, 5000)}
        print('%s of the file: %s' % (where, ', '.join('%d lines %d operations %.3f ms' % (n, x['ops'], x['ms']) for n, x in c.items())))
        check(where + ': the work of a record does not grow with the file (5000 lines against 500, under 2 times)', c[5000]['ops'] < 2 * c[500]['ops'], [c[500]['ops'], c[5000]['ops']])
        check(where + ': the record is right', all(x['ok'] for x in c.values()))
        check(where + ': a record in 5000 lines takes under 0.3 ms', c[5000]['ms'] < .3, c[5000]['ms'])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('hist_record')
