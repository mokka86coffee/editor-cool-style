# The syntax palettes (SYN in web/js/scene/looks.js, web/css/editor/syntax.css): nine rows of the menu, the choice survives a reload and an old saved
# one keeps its meaning; palettes 1–3 have the HTML and the colours they always had; in a new palette every class of a word has the colour of the
# table below (the table of «Палитры синтаксиса — план.md»), in the editor and in every window with code; no palette changes the width of a line.
#   python3 .claude/tests/syn_palettes.py        (SYN_DUMP=<file>: also writes the HTML and the computed colours of palettes 1–3, to diff two versions)
import json
from beacon_test import *

NAMES = ['гравировка', 'гравировка+', 'янтарь и лёд', 'сирень', 'полярное сияние', 'медь и патина', 'полночь и роза', 'мох', 'раскалённый металл']
KEYS = 'x k f d p t q v s n c o b0 b1 b2 z'.split()
NEW = {
    3: 'b4bcc9 cd84ea 6cb8ff e2a368 ee7580 efca80 5fc4cf f2f5fa a3d17f e2a368 667080 5fc4cf ffd84d de7ce0 4aa8ff b4bcc9',
    4: 'b0c4c9 5fe8ba ecfffa 8fe0ff ff9ccb bda4ff 8f9cff d3efe9 8ccfff ffc18f 56757f 5fd0d8 5fe8ba bda4ff ff9ccb 7c9ba3',
    5: 'bdbdb3 58c7b0 fff0dc f0b070 e0806a dcc27c 9dc3a0 e6dccb d9a27a ffc58f 6d7a72 7fb8ad e9c46a e0806a 58c7b0 8b978e',
    6: 'b8bdd2 98a4ff ffffff ffc79a ff8fab d3b8ff 86c8ff dfe3ff ffaebd ffd28a 6a7394 9fb0e8 ffd28a ff8fab 98a4ff 858dad',
    7: 'bac3ae a5dc6c fbfde9 f2c572 f0926e 6fd0b2 5fb89a dfe9c8 d6cf86 ffb074 6d7b65 8fc7a0 f2c572 6fd0b2 a5dc6c 8b957d',
    8: 'c4bcb5 ff8a50 fff6e6 ffd28c ff7d78 ffc95f e8a0c0 eee0d2 a3c8e2 ffb35c 7d7066 c9a78f ffc95f ff7d78 a3c8e2 968a82',
}
# class of a word -> the letter of the table; a call after a dot (f2 mb) is a call, a keyword or a name after a dot (k mb, v mi) is a property
WORD = {'x': 'x', 'k': 'k', 'f2': 'f', 'f2 mb': 'f', 'f2 mc': 'f', 'k mc': 'f', 't2': 't', 't': 'q', 'v': 'v', 'v mb': 'v', 'k mb': 'v', 'k mi': 'v',
        's': 's', 'n': 'n', 'u': 'n', 'c': 'c', 'o': 'o', 'p': 'o', 'o br': 'z'}
OLD = {   # palettes 1–3 as in code.css
    0: dict(x='8fa6b3', k='5f9ea3', f2='a9bcc7', t2='8fa6b3', t='6f8796', v='8fa6b3', s='b08a62', n='c98a4a', u='6fc1b8', c='50687a', o='a5b4ff', p='a9bcc7', **{'o br': 'a9bcc7'}),
    1: dict(x='9aaeb8', k='58b8ad', f2='dfe9ec', t2='7fa6d6', t='7fa6d6', v='8fb7b0', s='c9a06a', n='dd9a55', u='7fd0c4', c='4f6677', o='aab6ff', p='dfe9ec', **{'o br': 'dfe9ec'}),
    2: dict(x='a9b9c6', k='6fb6ff', f2='f2f6f8', t2='8fd3ff', t='8fd3ff', v='a9c4d8', s='ffc46b', n='ff9a4d', u='ffb880', c='4b6072', o='ffd9a0', p='f2f6f8', **{'o br': 'f2f6f8'}),
}
WINDOWS = ['hl', 'pkPrev', 'dfCode', 'rvCode', 'pocket', 'stick']
FILES = {
    'a.tsx': '''// a hook and markup
import React, { useState } from 'react';
type Props = { id: string; onPick?: (id: string) => void };
const PAGE_SIZE = 40;
export function List({ id, onPick }: Props) {
  const [open, setOpen] = useState<boolean>(false);
  const load = async (n: number) => { await api.get(id).then(r => r.items).catch(e => console.error(e)); };
  return <div style={{ color: open ? 'red' : "blue" }} onClick={() => onPick?.(id)}>{`n: ${items.map(i => i.id)}`}</div>;
}
''',
    'b.ts': '''/* two
   lines */
interface Row<T> { id: number; value: T; next?: Row<T> }
export const pick = <T,>(rows: Row<T>[], at = 0): T | undefined => rows[at] && rows[at].value;
switch (kind) { case 'a': run({ a: 1, b: [2, 3] }); break; default: stop(); }
''',
    'c.go': 'package main\n\nimport "fmt"\n\ntype Row struct {\n\tID int // the key\n}\n\nfunc main() {\n\ta, b := pair(1, "x")\n\tif err := run(Row{ID: a}); err != nil {\n\t\tfmt.Println(err, b)\n\t}\n}\n',
    'd.json': '{\n  "name": "beacon",\n  "list": [1, 2.5, true, null],\n  "in": { "a": "b" }\n}\n',
    'e.css': '/* one */\n.a:hover, #b > i { color: #ff8800; margin: 0 auto; width: calc(100% - 4px); }\n@media (max-width: 860px) { .a { display: none; } }\n',
}
rgb = lambda h: 'rgb(%d, %d, %d)' % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
HTML = "document.querySelector('#hl').innerHTML"
LOOK = "[...document.querySelectorAll('#hl span')].map(s => { const c = getComputedStyle(s); return [s.textContent, s.className, c.color, c.fontStyle, c.fontWeight, c.textShadow, c.transform].join('|'); })"
# the colour, slant and glow of a word of each class put into the window #id for a moment
PROBE = """(([id, classes]) => { const box = document.getElementById(id); if (!box) return null; const out = {};
  for (const c of classes) { const s = document.createElement('span'); s.className = c; s.textContent = 'a'; box.appendChild(s); const g = getComputedStyle(s); out[c] = [g.color, g.fontStyle, g.textShadow]; s.remove(); }
  return out; })"""
WIDTHS = "[...document.querySelectorAll('#hl .l')].map(l => { const r = document.createRange(); r.selectNodeContents(l); return r.getBoundingClientRect().width; })"

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)
    dump = {}; htmls = {}
    for f in FILES:                                                           # palettes 1–3
        open_file(pg, f); time.sleep(.3)
        for i in range(3):
            ev(pg, f'(setSyn({i}), draw())'); time.sleep(.1); htmls[f, i] = ev(pg, HTML); dump[f'{f} {i}'] = [htmls[f, i], ev(pg, LOOK)]
        check(f'{f}: one HTML in palettes 1–3', htmls[f, 0] == htmls[f, 1] == htmls[f, 2])
    if os.environ.get('SYN_DUMP'): json.dump(dump, open(os.environ['SYN_DUMP'], 'w'), ensure_ascii=False, indent=1)
    for i, want in OLD.items():
        ev(pg, f'setSyn({i})'); got = pg.evaluate(PROBE, ['hl', list(want)]); bad = {c: got[c][0] for c in want if got[c][0] != rgb(want[c])}
        check(f'{NAMES[i]}: the colours as they were', not bad, bad)

    ev(pg, 'setSyn(0)'); seen = []                                            # the menu
    for _ in range(len(NAMES)): seen.append(ev(pg, "$('synBtn').textContent")); pg.click('#synBtn'); time.sleep(.1)
    check('the menu walks through the nine names in the order of the owner', seen == [f'синтаксис {i + 1}/9 · {n}' for i, n in enumerate(NAMES)], seen)
    check('after the ninth comes the first', '1/9 · гравировка' in ev(pg, "$('synBtn').textContent"))
    pg.click('#synBtn', modifiers=['Shift']); check('Shift+click goes back', NAMES[8] in ev(pg, "$('synBtn').textContent"))
    for i in (2, 3, 8):                                                       # 2: a choice saved before the new palettes came
        ev(pg, f'setSyn({i})'); wait(pg, '!pf.dirty.size && !pf.saving', 'the settings to be saved'); pg.reload(); ready(pg)
        check(f'a saved {i} is «{NAMES[i]}» after a reload', ev(pg, "[$('synBtn').textContent, document.documentElement.dataset.syn, localStorage.getItem('beacon-syn')]") == [f'синтаксис {i + 1}/9 · {NAMES[i]}', str(i), str(i)])

    open_file(pg, 'a.tsx'); time.sleep(.3)
    for i in range(len(NAMES)):                                               # the number in SYN and the colours in syntax.css belong together
        ev(pg, f'setSyn({i})'); var, cls = ev(pg, "[getComputedStyle(document.documentElement).getPropertyValue('--sk').trim(), document.documentElement.classList.contains('syn-deep')]")
        check(f'{NAMES[i]}: ' + ('has variables and syn-deep' if i in NEW else 'has neither'), (bool(var), cls) == ((True, True) if i in NEW else (False, False)), [var, cls])
    for i, row in NEW.items():
        ev(pg, f'(setSyn({i}), draw())'); time.sleep(.1); tab = dict(zip(KEYS, row.split()))
        names = [w for w in WINDOWS if ev(pg, f"!!$('{w}')")]; bad = []
        for w in names:
            got = pg.evaluate(PROBE, [w, list(WORD)])
            bad += [(w, c, got[c][0]) for c, k in WORD.items() if got[c][0] != rgb(tab[k])]
            bad += [(w, c, 'slant') for c in WORD if got[c][1] != ('italic' if c in ('k', 'c') else 'normal')]
            if got['o'][2] != got['x'][2]: bad.append((w, 'o', 'glow'))
        check(f'{NAMES[i]}: the colours of the table in {len(names)} windows', len(names) >= 4 and not bad, [names, bad[:6]])
        base = ev(pg, "getComputedStyle(document.getElementById('hl')).color"); check(f'{NAMES[i]}: the plain text of #hl', base == rgb(tab['x']), base)

    worst = (0, '')                                                           # the slant keeps the width of a glyph: the code lies under #ta
    for f in range(ev(pg, 'FONTS.length')):
        for z in range(3):
            ev(pg, f'(setSyn(0), setSize({z}), setFont({f}))'); pg.evaluate("async () => { await document.fonts.ready; await new Promise(r => setTimeout(r, 60)); relayout(); }")
            a = ev(pg, WIDTHS); ev(pg, 'setSyn(3)'); b = ev(pg, WIDTHS)
            s = pg.evaluate("""() => { const w = c => { const e = document.createElement('span'); e.className = c; e.textContent = 'export const fjWi '.repeat(5).slice(0, 80); document.getElementById('hl').appendChild(e); const r = e.getBoundingClientRect().width; e.remove(); return r; }; return Math.abs(w('k') - w('x')); }""")
            worst = max(worst, (max([s] + [abs(p - q) for p, q in zip(a, b)]), ev(pg, f'FONTS[{f}][0]') + f', size {z}'))
            if len(a) != len(b): worst = (999, 'lines')
    check('ten fonts, three sizes: a line is as wide as in palette 1, 80 slanted glyphs as wide as upright ones', worst[0] <= .01, worst)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('syn_palettes')
