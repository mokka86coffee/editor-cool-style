# «плита», step 1: slabSplit (web/js/editor/slab-split.js) on the samples of fixtures/slab and small examples, run in the page opened as a file (no server).
#   python3 .claude/tests/slab_split.py
# For every example: each line that is not blank is in exactly one part, the links lead to lines that exist and go both ways. Then the names of the parts, the links, the time on ~2000 lines.
import json, pathlib
from beacon_test import *

FIX = pathlib.Path(REPO, '.claude', 'tests', 'fixtures', 'slab'); fix = lambda n: (FIX / n).read_text(encoding='utf-8')
IMPORTS = "import { A } from './a';\nimport type { B } from '../b';\n\n"
SMALL = '''export class Small {
  private n = 0;
  one() {
    this.n++;
  }
  two() {
    this.one();
  }
}
'''
NOSEMI = '''import { Api } from './api'

export class Store {
  private items = new Map()
  private busy = false

  constructor(private api: Api) {
    this.busy = false
  }

  // reads one
  load(id) {
    this.busy = true
    return this.api.get(id)
  }

  clear() {
    this.items.clear()
    this.load(1)
  }
}
'''
DECO = '''import { Input } from 'kit';

@Component({
  selector: 'x-y',
  html: '',
})
export class Panel {
  @Input() name = '';
  @Input({ need: true }) size: number;
  @Listen('click', ['$event'])
  onClick(e) {
    this.show(this.name);
  }
  *walk() {
    yield this.size;
  }
  private show(n) {
    log(n);
  }
}
'''
FUNCS = '''import { x } from './x';

const LIMIT = 5;

/* a long
 * note
 * about
 * the first */
export function first(a: number) {
  return second(a) + LIMIT;
}

export interface Row {
  id: string;
  at: number;
}

const second = (a: number) => {
  return a * 2;
};
function third(r: Row) {
  return first(1);
}
'''
GO = '''package main

import (
	"fmt"
	"net/http"
)

type Store struct {
	rows []string
	n    int
}

// Get reads
func (s *Store) Get(i int) string {
	return s.rows[i]
}

func (s *Store) Print() {
	fmt.Println(s.Get(0))
	http.Get("x")
}

func main() {
	st := &Store{}
	st.Print()
	help()
}

func help() {
	http.Get("y")
}
'''
PY = "# note\nimport os\nfrom sys import argv\n\ndef f():\n    return os.name\n\nprint(f())\n"
TAIL = SMALL + "\nfunction after(a) {\n  const s = new Small();\n  s.one();\n  return a;\n}\n"
TYPING = "export const Box = () => {\n  const [a, b] = useState(0);\n  const c = a + 1;\n  return (\n    <div>\n      <b>{c}</b>\n    </div"
CASES = {
 'component': ('src/NotePanel.tsx', fix('NotePanel.tsx')), 'one class': ('src/TaskQueue.ts', fix('TaskQueue.ts')), 'a small class': ('QueueReport.ts', fix('QueueReport.ts')),
 'two classes': ('two.ts', fix('TaskQueue.ts') + '\n' + '\n'.join(fix('QueueReport.ts').split('\n')[3:])), 'class without semicolons': ('store.ts', NOSEMI), 'decorators': ('panel.ts', DECO),
 'only functions': ('f.ts', FUNCS), 'Go': ('m.go', GO), 'unknown language': ('a.py', PY), 'unknown language, no imports': ('a.css', 'a {\n  color: red;\n}\n\nb {\n}\n'),
 'empty': ('e.ts', ''), 'only blank lines': ('e.go', '\n  \n\n'), 'only imports': ('i.ts', IMPORTS), 'a function after a class': ('t.ts', IMPORTS + TAIL),
 'a tag being typed': ('box.tsx', TYPING), 'a broken file': ('b.tsx', 'export class A {\n  x() {\n    if (a {\n'), 'a component without semicolons': ('n.tsx', "import { x } from 'x'\n\nexport function Box() {\n  const [a, b] = useState(0)\n  const go = () => {\n    b(1)\n  }\n  return <i onClick={go}>{a}</i>\n}\n"),
 'decorators, no semicolons': ('p.ts', DECO.replace(';', '')),
 'no path': ('', 'a\nb'), 'CRLF': ('w.ts', SMALL.replace('\n', '\r\n')),
}
RUN = """([path, text]) => { const w = slabSplit(text, path), all = w.flatMap(x => x.parts), L = text.split('\\n'), n = L.map(() => 0), bad = [];
  for (const p of all) { for (let i = p.a; i <= p.b; i++) n[i]++; for (const [q, k] of p.out) if (!q.inn.includes(p) || !(k >= 0 && k <= p.b - p.a) || q === p) bad.push(p.name + '>' + q.name);
    for (const q of p.inn) if (!q.out.some(o => o[0] === p)) bad.push(p.name + '<' + q.name);
    const keys = Object.keys(p).join(); if (keys !== 'tag,name,sig,kind,a,b,ids,d,el,self,own,out,inn') bad.push(keys); }
  L.forEach((l, i) => { if (n[i] > 1 || (l.trim() && n[i] !== 1)) bad.push(`line ${i}: ${n[i]} parts`); });
  return { wings: w.map(x => [x.name, x.small]), parts: w.map(x => x.parts.map(p => `${p.tag ? p.tag + ' ' : ''}${p.name} ${p.a}-${p.b}`)),
    out: Object.fromEntries(all.map(p => [p.name, p.out.map(([q, k]) => q.name + ':' + k)])), cross: w[0].parts.some(p => p.out.concat(p.inn.map(q => [q])).some(([q]) => w[1].parts.includes(q))), bad }; }"""
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "typeof slabSplit === 'function'", 'slabSplit')
    R = {n: pg.evaluate(RUN, list(c)) for n, c in CASES.items()}
    if os.environ.get('SLAB_SHOW'): print(json.dumps(R, ensure_ascii=False, indent=1))
    for n, r in R.items(): check(f'{n}: two wings, every line in one part, links both ways', len(r['wings']) == 2 and not r['bad'], r['bad'][:5])
    names = lambda n: [' '.join(p.split(' ')[:-1]) for w in R[n]['parts'] for p in w]
    def parts(n, want): check(f'{n}: the parts', R[n]['parts'] == want, json.dumps(R[n]['parts'], ensure_ascii=False))
    def wings(n, want): check(f'{n}: the names of the wings', R[n]['wings'] == want, json.dumps(R[n]['wings'], ensure_ascii=False))
    def uses(n, p, want): check(f'{n}: what {p} uses', R[n]['out'].get(p) == want, json.dumps(R[n]['out'].get(p), ensure_ascii=False))
    r = R['component']; wings('component', [['NotePanel', 'логика'], ['Что рисует', 'src/NotePanel.tsx']])
    check('component: logic on the left', all(x in names('component') for x in ['импорты', 'тип NotePanelProps', 'пропсы', 'хук useNotes', 'эффект keepPickedInView', 'функция pick']) and any('функция pick ' in x for x in r['parts'][0]), r['parts'][0])
    check('component: exits, a block and elements on the right', [x.rsplit(' ', 1)[0] for x in r['parts'][1]][:4] == ['выход если error', 'выход если loading && !notes', 'блок head', 'section'], r['parts'][1])
    check('component: markup uses logic', any(x.startswith('pick:') for x in r['out']['article']), r['out'])
    wings('one class', [['TaskQueue', 'src/TaskQueue.ts'], ['TaskQueue', 'продолжение, 5 карточек']])
    check('one class: the halves are linked', R['one class']['cross'], R['one class']['out'])
    check('one class: tick uses isBusy, fields and run', [x.split(':')[0] for x in R['one class']['out']['tick']] == ['поля', 'isBusy', 'run'], R['one class']['out']['tick'])
    wings('two classes', [['TaskQueue', 'two.ts'], ['QueueReport', 'two.ts']])
    check('two classes: `this.` does not lead into the other class', not R['two classes']['cross'], R['two classes']['out'])
    parts('class without semicolons', [['импорты 0-0', 'поля 2-4', 'constructor 6-8'], ['load 10-14', 'clear 16-20']]); uses('class without semicolons', 'clear', ['поля:1', 'load:2'])
    parts('decorators', [['импорты 0-0', 'поля 2-8'], ['onClick 9-12', 'walk 13-15', 'show 16-19']]); uses('decorators', 'onClick', ['поля:2', 'show:2'])
    parts('decorators, no semicolons', [['импорты 0-0', 'поля 2-8'], ['onClick 9-12', 'walk 13-15', 'show 16-19']])
    parts('only functions', [['импорты 0-0', 'функция first 2-10'], ['тип Row 12-15', 'функция second 17-19', 'функция third 20-22']]); uses('only functions', 'third', ['first:1', 'Row:0'])
    parts('Go', [['импорты 0-5', 'тип Store 7-10', 'функция Store.Get 12-15'], ['функция Store.Print 17-20', 'функция main 22-26', 'функция help 28-30']])
    uses('Go', 'Store.Print', ['Store:0', 'Store.Get:1']); uses('Go', 'help', [])
    parts('unknown language', [['импорты 0-2'], ['файл 4-7']]); parts('unknown language, no imports', [['файл 0-5'], []]); parts('empty', [[], []])
    parts('a function after a class', [['импорты 0-1', 'поля 3-4', 'one 5-7'], ['two 8-11', 'функция after 13-17']])
    parts('a component without semicolons', [['импорты 0-0'], ['функция Box 2-8']])
    big = (fix('NotePanel.tsx') + '\n' + fix('TaskQueue.ts') + '\n' + fix('QueueReport.ts')); one = '\n'.join([big] * 8)
    body = '\n'.join(l for k in range(24) for l in fix('TaskQueue.ts').split('\n')[13:-2]); cls = '\n'.join(fix('TaskQueue.ts').split('\n')[:13]) + '\n' + body + '\n}\n'
    np = fix('NotePanel.tsx').split('\n'); comp = '\n'.join(np[:103] + np[103:119] * 118 + np[119:])
    for n, path, t in (('samples one after another', 'x.tsx', one), ('one class', 'x.ts', cls), ('one component', 'x.tsx', comp), ('plain file', 'x.py', one)):
        ms, k = pg.evaluate("""([p, t]) => { const m = []; let w; for (let i = 0; i < 15; i++) { const a = performance.now(); w = slabSplit(t, p); m.push(performance.now() - a); } return [m.slice(4).sort((a, b) => a - b)[5], w[0].parts.length + w[1].parts.length]; }""", [path, t])
        print(f'     {n}: {len(t.splitlines())} lines, {k} parts, {ms:.1f} ms'); check(f'{n}: not slower than 150 ms', ms < 150, ms)
    check('no console errors', not pg.errs, pg.errs)
done('slab_split')
