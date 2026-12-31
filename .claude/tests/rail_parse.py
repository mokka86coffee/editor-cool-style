# «подсветка», step 1: railParse (web/js/editor/rail-parse.js) on small examples, run in the page opened as a file (no server).
#   python3 .claude/tests/rail_parse.py
# Then the cost of a parse on the code of the project itself: how many times it runs a regular expression (a counter, the check) and its time (a hint).
#   RAIL_BASE=<commit> python3 .claude/tests/rail_parse.py   also compares every block and every header with the parser of that commit,
#   on all web/js/** and *.go: for a change that must not alter the result
import json, pathlib, subprocess
from beacon_test import *

CASES = {
 'a variable set to a call with a function over several lines is a block named after the variable; one line is not': ('tsx', '''const onSave = useCallback(async (order: Order) => {
  await saveOrder(order);
}, [toast]);
const q = useQuery(() => {
  x();
}, []);
const r = await api.retry(function () {
  go();
});
const xs = items.map((x) => x * 2);
const s = createSlice({
  a: 1,
});''', ['onSave 0-2 0 -1', 'q 3-5 0 -1', 'r 6-8 0 -1']),
 'destructuring set to a call with a function over several lines is a block named after the called function; one line and plain destructuring are not': ('tsx', '''const [value, setValue] = useState<string | number>(() => {
  return '';
});
let {a, b} = useMemo(() => {
  return {a: 1, b: 2};
}, []);
const { data } = await api.retry(function () {
  return go();
});
var [x, y] = useState(() => {
  return 1;
});
const [c, d] = useState(() => 1);
const [e, f] = pair;
const {g} = obj;''', ['useState 0-2 0 -1', 'useMemo 3-5 0 -1', 'api.retry 6-8 0 -1', 'useState 9-11 0 -1']),
 'class with methods, arrows nested 4 deep, overload, one-line method': ('ts', '''export class OrderStore {
  private items = new Map<string, Order>();
  constructor(private api: Api) {
    this.x = 1;
  }
  async load(userId: string) {
    const rows = await this.api.get('/o?u=' + userId);
    const normalize = (row: RawOrder) => {
      const parseDate = (s: string) => {
        const deep = () => {
          return 1;
        };
        return Number.isNaN(t) ? 0 : t;
      };
      return { ...row, at: parseDate(row.at) };
    };
    rows.map(normalize).forEach((o) => this.items.set(o.id, o));
  }
  get(id: string) { return this.items.get(id) ?? null; }
  over(a: string): void;
}''', ['OrderStore 0-20 0 -1', 'constructor 2-4 1 0', 'load 5-17 1 0', 'normalize 7-15 2 2', 'parseDate 8-13 3 3', 'deep 9-11 4 4', 'get 18-18 1 0']),
 'call blocks: useEffect, useEffect (name); one-line callback and .map chain are not blocks; strings, templates, regex, comments, JSX': ('tsx', '''function App() {
  useEffect(() => {
    load();
  }, []);
  useEffect(function asdasd() {
    go();
  });
  const xs = items.map(x => x * 2);
  items
    .map(x => {
      return x;
    });
  useEffect(() => { one(); }, []);
  const s = `a ${ {x: 1}.x } }}} ${'{'}`;
  const re = /[{(]+/g; // { ( comment
  /* { */ const t = "}}}";
  return <div>don't {x} <br /></div>;
}
describe('x', () => {
  it('y', async () => {
    expect(1).toBe(1);
  });
});''', ['App 0-17 0 -1', 'useEffect 1-3 1 0', 'useEffect (asdasd) 4-6 1 0', 'describe 18-22 0 -1', 'it 19-21 1 3']),
 'Go: func, methods Type.Name (pointer and generic receivers), closures and braces in strings are not counted': ('go', '''package main
func main() {
	s := "{{"
	r := '{'
	q := `{
	`
	f := func() {
		x()
	}
}
func (r *Store) Get(id string) (T, error) {
	return nil, nil
}
func (s *Set[K]) Add(k K) {
}''', ['main 1-9 0 -1', 'Store.Get 10-12 0 -1', 'Set.Add 13-14 0 -1']),
 'an unclosed bracket in the middle: nothing throws, the next functions are found': ('js', '''function a() {
  if (x {
    y();
  }
}
function b() {
  return 1;
}
function c() {
  const z = (1;
''', ['a 0-4 0 -1', 'b 5-7 0 -1', 'c 8-10 0 -1']),
 'Go: a return type with braces is not the body': ('go', """func f() interface{} {
	return nil
}
func g() map[string]struct{} {
	x := 1
}""", ['f 0-2 0 -1', 'g 3-5 0 -1']),
 'TS: a return type with braces is not the body (function and method)': ('ts', """function f(): Promise<{a:number}> {
  return x;
}
class C {
  foo(): {a:number} {
    return y;
  }
}""", ['f 0-2 0 -1', 'C 3-7 0 -1', 'foo 4-6 1 1']),
 'a brace at the start of a line is not an object: no false method blocks': ('js', """function h() {
  if (x)
  {
    go()
    if (y) { z(); }
  }
}""", ['h 0-6 0 -1']),
 'type parameters over several lines: the first line has no parenthesis, no arrow and no `function` (a comma outside any bracket ends the header: h, i are not blocks)': ('ts', '''const f = <T extends { a: A,
  b: B }>(o: T) => {
  return o;
};
const g = <T extends [A,
  B]>(o: T) => {
  return o;
};
export const h = async <T extends object,
  K>(o: T, k: K) => {
  return o;
};
const i = <T,
  K>(o: T) => {
  return o;
};
const el = <p>Hello,
  you</p>;''', ['f 0-3 0 -1', 'g 4-7 0 -1']),
 'another language: nothing': ('md', 'function a() {\n}\n', []),
}
SHOW = "([e, t]) => railParse(t, e).list.map(o => `${o.name} ${o.a}-${o.b} ${o.d} ${o.p}`)"
SRC = [(p.suffix[1:], p.read_text(encoding='utf-8')) for p in [*sorted(pathlib.Path(REPO, 'web', 'js').rglob('*.js')), *sorted(pathlib.Path(REPO).glob('*.go'))]]
BIG = {'js': '\n'.join(t for e, t in SRC if e == 'js').split('\n'), 'go': '\n'.join(t for e, t in SRC if e == 'go').split('\n')}
# test() and match() run exec too, so one counter sees them all; the time is the median of 15 parses after a warm-up, without the counter
COST = """([e, t]) => { const real = RegExp.prototype.exec; let n = 0; RegExp.prototype.exec = function (s) { n++; return real.call(this, s); };
  try { railParse(t, e); } finally { RegExp.prototype.exec = real; }
  const ms = []; for (let i = 0; i < 25; i++) { const a = performance.now(); railParse(t, e); ms.push(performance.now() - a); } return [n, ms.slice(10).sort((a, b) => a - b)[7]]; }"""
SAME = """([old, src]) => { const o = new Function(old + '; return { railParse, railHead };')(), bad = []; let blocks = 0, heads = 0; const js = x => JSON.stringify(x);
  for (const [e, t] of src) {
    for (const x of e === 'go' ? ['go'] : ['js', 'ts', 'tsx']) { const a = o.railParse(t, x), b = railParse(t, x); blocks += a.list.length; if (js(a) !== js(b)) bad.push('list ' + x + ' ' + t.slice(0, 60)); }
    for (const l of t.split('\\n')) for (const top of ['', 'obj', 'cls']) { const a = js(o.railHead(l, e !== 'go', e === 'go', top)); if (a !== 'null') heads++; if (a !== js(railHead(l, e !== 'go', e === 'go', top))) bad.push(top + ' ' + l.slice(0, 120)); }
  }
  return { blocks, heads, bad: bad.slice(0, 5), n: bad.length }; }"""
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "typeof railParse === 'function'", 'railParse')
    for name, (ext, src, want) in CASES.items():
        got = pg.evaluate(SHOW, [ext, src]); check(name, got == want, json.dumps(got, ensure_ascii=False))
    got = pg.evaluate("['a.ts','b.TSX','c.mjs','d.go','e.vue','f.md','g.mts','h.CTS'].map(railLangOf).join(',')"); check('railLangOf: ts/tsx/js/go yes, .mts and .cts as ts, vue/md no', got == 'ts,tsx,mjs,go,,,ts,ts', got)
    # D442: .mts and .cts are painted as .ts, line for line, type arguments and regular expressions too
    PAINTED = "([p, src]) => { const L = langOf(p), st = scan(src, L).states; return src.split('\\n').map((l, i) => paint(l, st[i], L)); }"
    TS = "import { a } from 'node:fs';\ntype Row<T> = { id: number; next?: Row<T> };\nconst RE = /[`\"']x/g, r = <Row<string>>get<Row<string>[]>(`n ${a}`);\nexport const id = <T>(x: T): T => x; // note\nexport class S { private m = new Map<string, number>(); }"
    want = pg.evaluate(PAINTED, ['a.ts', TS])
    for p in ('a.mts', 'a.cts'): got = pg.evaluate(PAINTED, [p, TS]); check(f'{p} is painted as a.ts', got == want and '<' in ''.join(got), [x for x in zip(got, want) if x[0] != x[1]][:2])
    js = pg.evaluate("['a.ts', 'a.mts', 'a.cts', 'a.tsx', 'a.mjs', 'a.cjs', 'a.vue'].map(p => { const L = langOf(p); return p + ' ' + !!L.ts + ' ' + !!L.jsx; })")
    check('types and <Tag> by the extension', js == ['a.ts true false', 'a.mts true false', 'a.cts true false', 'a.tsx true true', 'a.mjs false true', 'a.cjs false true', 'a.vue false true'], js)
    for ext, lines in BIG.items():
        for n in (200, 1200, 4900):
            rx, ms = pg.evaluate(COST, [ext, '\n'.join(lines[:n])]); print(f'     {ext}, {n} lines: {rx} regular expressions, {ms:.2f} ms')
            check(f'{ext}, {n} lines: regular expressions in total, at most 5 for each line on average', rx <= n * 5, rx)   # one per character would be 20 and more
    if os.environ.get('RAIL_BASE'):
        old = subprocess.run(['git', '-C', str(REPO), 'show', os.environ['RAIL_BASE'] + ':web/js/editor/rail-parse.js'], capture_output=True, text=True, check=True).stdout
        r = pg.evaluate(SAME, [old, SRC + [(e, t) for e, t, _ in CASES.values() if e != 'md']]); print(f"     compared with {os.environ['RAIL_BASE']}: {len(SRC)} files, {r['blocks']} blocks, {r['heads']} headers")
        check('the same blocks and headers as the parser of RAIL_BASE', not r['n'], r)
    check('no console errors', not pg.errs, pg.errs)
done('rail_parse')
