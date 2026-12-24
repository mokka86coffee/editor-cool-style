# D99: in TS/TSX every called name gets the "call" class, also name<T>(…); names inside type arguments get the "type" class whatever their case
#   (TCellCoord, HTMLElement as well as number); names after a dot stay "member", passed names stay plain text. Syntax looks 2 and 3, and the new ones (from the 4th), where a built-in type
#   has a colour of its own and a call after a dot is coloured as a call.
#   python3 .claude/tests/d99.py
from beacon_test import *
REF_PY = [['x', 'o', 'x', 'o', 'x'], ['x', 'o', 'f2', 'o br', 'x', 'o br'], ['t2', 'o', 'n']]
REF_GO = [['k', 'x', 't'], ['k', 'x', 'o br', 'o br', 'x'], ['k', 't2', 'o', 'x', 'o', 'x', 'o', 'o br', 'x', 'o br']]

CODE = '''const {updater, forceUpdate} = useForceUpdate();
const outerContainer = usePassedRef<HTMLDivElement>(outerRef);
const {edgeScroll} = useEdgeScroll(outerContainer.current);
const cellsData = useUpdatedRef<TCellData>(gridMatrix || _cellsData);
const rowTerminalNodes = useUpdatedRef<TTerminalNodes>(_rowTerminalNodes);
const offset = useUpdatedRef<TOffset|Readonly<TOffset>>(_offset);
const isMouseDown = useRef<boolean>(false);
const loadedRows = useRef<[number, number][]>([]);
const selectedCell = useRef<[TCellCoord, TCellCoord]>([0, 0]);
const hoveredCellElement = useRef<null | HTMLElement>(null);
a.b();
if (x) y = a < b > (c);
return (x);
const st = useState<{a: number}>(init);
const cb = useRef<() => void>(noop);
const ab = useRef<A & B>(nil);
x1 < y1 && z1 > (w1);
for (i=0; i<n1; i++) {}
if (a2<b2 && c2>(d2)) {}
'''
TSONLY = '''const f = <T>(x: T) => x;
const g = <T extends Foo>(y: T) => y;
const h = <Bar>bar;
'''
# other languages keep the old rule for capitals; classes taken on main before the patch
OTHER = {'ref.py': ('X = N * T\nerr = IOError(URLs)\nZz = 1\n', REF_PY), 'ref.go': ('var T int\ntype URLs []IOError\nvar Zz = f<g>(h)\n', REF_GO)}
JSX = CODE + '''const v = <Grid onItemsRendered={eventHandlers.handleItemsRendered} onClick={handleClick}><div>t</div></Grid>;
'''
CALLS = ['useState', 'useForceUpdate', 'usePassedRef', 'useEdgeScroll', 'useUpdatedRef', 'useRef']
TYPES = ['HTMLDivElement', 'TCellData', 'TTerminalNodes', 'TOffset', 'Readonly', 'boolean', 'number', 'TCellCoord', 'HTMLElement']
# every word of the painted layer: [text, class, colour]
WORDS = "[...document.querySelectorAll('#hl .l span')].filter(s => /^[\\w$]+$/.test(s.textContent)).map(s => [s.textContent, s.className, getComputedStyle(s).color])"

BIN = build()
with browser() as br:
    srv = start(BIN, project({'grid.ts': CODE + TSONLY, 'grid.tsx': JSX, **{k: v[0] for k, v in OTHER.items()}}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)
    for f in ('grid.ts', 'grid.tsx'):
        open_file(pg, f)
        for syn in range(1, ev(pg, "SYN.length")):
            deep = syn >= ev(pg, "SYN_DEEP")
            ev(pg, "(setSyn(%d), draw())" % syn); time.sleep(.2)
            ws = ev(pg, WORDS); at = lambda w: [(c, col) for t, c, col in ws if t == w]
            tag = '%s, look %d: ' % (f, syn + 1)
            call = at('useForceUpdate')[0]
            for w in CALLS:
                check(tag + w + ' is a call like useForceUpdate', at(w) and all(c == call[0] and col == call[1] for c, col in at(w)), at(w))
            plain = at('outerRef')[0][1]; typ = at('boolean')[0][1]; typ2 = at('TCellData')[0][1]; check(tag + 'built-in and own types: ' + ('two colours' if deep else 'one colour'), (typ != typ2) == deep, (typ, typ2))
            check(tag + 'a type looks unlike plain text', typ != plain, (typ, plain))
            for w in TYPES:
                check(tag + w + ' is a type (class t/t2, the colour of its kind)', at(w) and all(c in ('t', 't2') and col == (typ if c == 't' else typ2) for c, col in at(w)), at(w))
            check(tag + 'null stays a literal', all(c == 'n' for c, _ in at('null')), at('null'))
            check(tag + 'outerContainer.current: member colour, not call', at('current') and 'mb' in at('current')[0][0] and at('current')[0][1] != call[1], at('current'))
            bb = [x for x in ws if x[0] == 'b']
            check(tag + 'a.b(): b has the ' + ('call' if deep else 'member') + ' colour', bb and 'mb' in bb[0][1] and (bb[0][2] == call[1]) == deep, bb)
            check(tag + 'comparisons and for/if guards: no call', all('f2' not in c for w in ('x1', 'y1', 'z1', 'i', 'n1', 'a2', 'b2', 'c2') for c, _ in at(w)), [(w, at(w)) for w in ('y1', 'i', 'a2', 'b2')])
            if f == 'grid.ts':
                check(tag + 'generic arrow and cast in .ts: T, Foo, Bar are types', all(at(w) and all(c in ('t', 't2') for c, _ in at(w)) for w in ('T', 'Foo', 'Bar')), [(w, at(w)) for w in ('T', 'Foo', 'Bar')])
            check(tag + 'a < b > (c), if (x), return (x): no call', all('f2' not in c for w in ('a', 'b', 'x', 'if', 'return') for c, _ in at(w)[-1:]), [(w, at(w)) for w in ('a', 'b', 'x')])
            if f == 'grid.tsx':
                check(tag + 'eventHandlers.handleItemsRendered: member colour, not call', at('handleItemsRendered') and 'mb' in at('handleItemsRendered')[0][0] and at('handleItemsRendered')[0][1] != call[1], at('handleItemsRendered'))
                check(tag + 'onClick={handleClick}: plain text', at('handleClick') == [('x', plain)], at('handleClick'))
                check(tag + 'JSX tags <Grid>, <div> are not types', all(c not in ('t', 't2') for w in ('Grid', 'div') for c, _ in at(w)), (at('Grid'), at('div')))
    for f, (src, ref) in OTHER.items():
        open_file(pg, f); got = [line_classes(pg, n)[1] for n in (1, 2, 3)]
        check(f + ': classes as on main before the patch', got == ref, got)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d99')
