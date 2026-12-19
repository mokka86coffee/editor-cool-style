# «подсветка», step 1: railParse (web/js/editor/rail-parse.js) on small examples, run in the page opened as a file (no server).
#   python3 .claude/tests/rail_parse.py
import json, pathlib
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
 'another language: nothing': ('md', 'function a() {\n}\n', []),
}
SHOW = "([e, t]) => railParse(t, e).list.map(o => `${o.name} ${o.a}-${o.b} ${o.d} ${o.p}`)"
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "typeof railParse === 'function'", 'railParse')
    for name, (ext, src, want) in CASES.items():
        got = pg.evaluate(SHOW, [ext, src]); check(name, got == want, json.dumps(got, ensure_ascii=False))
    check('railLangOf: ts/tsx/js/go yes, vue/md no', pg.evaluate("['a.ts','b.TSX','c.mjs','d.go','e.vue','f.md'].map(railLangOf).join(',')") == 'ts,tsx,mjs,go,,', pg.evaluate("['a.ts','b.TSX','c.mjs','d.go','e.vue','f.md'].map(railLangOf).join(',')"))
    check('no console errors', not pg.errs, pg.errs)
done('rail_parse')
