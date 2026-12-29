# «плита», step 1: slabSplit (web/js/editor/slab-split.js) on the samples of fixtures/slab and small examples, run in the page opened as a file (no server).
#   python3 .claude/tests/slab_split.py
# For every example: each line that is not blank is in exactly one part (the closing lines round an element of the markup are in none), the links lead to lines that exist and go both ways. Then the names of the parts, the links, the time on ~2000 lines.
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
NOTES = """import { x } from 'x'; /* from x */

export class Tail {
  private a = 1; // first
  private b = 2; /* note */
  private c = 3; /* a note
    of two lines; */
  run() { /* it's; */
    return this.b;
  } /* end of run */
  private late = 4; /* a field after a method: only the main way makes a card of it */
  stop(/* nothing */) {
    this.run(); /* (( */
  }
}
"""
REGEX = r"""import { x } from 'x';

export class Match {
  private a = 'http://a'; // text
  private b = /^https?:\/\//;
  private c = [/[//"]/g, /'\/\//];
  test(s) {
    return /\/\/ {/.test(s) || this.b.test(s);
  }
  private late = /[/]\/\//;
  half(n) {
    this.test(n / 2); // n / 2; {
  }
}
"""
noted = lambda t, ends: '\n'.join(l + ' /* it\'s (a note */' if l.endswith(ends) else l for l in t.split('\n'))   # the same file with a comment at the end of its lines
LONG = 'const a=1;' * 2000
CASES = {
 'comments at the end': ('tail.ts', NOTES), 'regular expressions': ('match.ts', REGEX),
 'one class, noted': ('src/TaskQueue.ts', noted(fix('TaskQueue.ts'), (';', '}'))), 'component, noted': ('src/NotePanel.tsx', noted(fix('NotePanel.tsx'), ';')),
 'a long line': ('min.ts', IMPORTS + SMALL + LONG + '\n'), 'a long line with an import': ('min.js', 'import{a}from"./a";' + LONG),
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
  const right = w[1].parts, first = Math.min(...right.filter(p => p.el).map(p => p.a)), shut = (l, i) => i > first && /^(?:<\/[\w.]*>|[)}\]>;,\s])+$/.test(slabBare(l).trim()), free = L.flatMap((l, i) => l.trim() && !n[i] ? [i] : []);
  L.forEach((l, i) => { if (n[i] > 1 || (l.trim() && !n[i] && !shut(l, i))) bad.push(`line ${i}: ${n[i]} parts`); });
  const inside = w.map(x => x.parts.reduce((s, p) => s + p.out.filter(([q]) => x.parts.includes(q)).length, 0));
  return { wings: w.map(x => [x.name, x.small]), parts: w.map(x => x.parts.map(p => `${p.tag ? p.tag + ' ' : ''}${p.name} ${p.a}-${p.b}`)),
    out: Object.fromEntries(all.map(p => [p.name, p.out.map(([q, k]) => q.name + ':' + k)])), cross: w[0].parts.some(p => p.out.concat(p.inn.map(q => [q])).some(([q]) => w[1].parts.includes(q))), inside, links: all.reduce((s, p) => s + p.out.length, 0), free, bad }; }"""
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "typeof slabSplit === 'function'", 'slabSplit')
    R = {n: pg.evaluate(RUN, list(c)) for n, c in CASES.items()}
    if os.environ.get('SLAB_SHOW'): print(json.dumps(R, ensure_ascii=False, indent=1))
    for n, r in R.items(): check(f'{n}: two wings, every line in one part, links both ways', len(r['wings']) == 2 and not r['bad'], r['bad'][:5])
    # files that are not cut, and small ones where nobody uses anybody; every other example must have links, or the check above says nothing
    ALONE = {'a long line', 'a long line with an import', 'unknown language', 'unknown language, no imports', 'empty', 'only blank lines', 'only imports', 'a broken file', 'a tag being typed', 'a component without semicolons', 'no path'}
    for n, r in R.items(): check(f'{n}: ' + ('no links' if n in ALONE else 'there are links'), (r['links'] == 0) == (n in ALONE), r['out'])
    names = lambda n: [' '.join(p.split(' ')[:-1]) for w in R[n]['parts'] for p in w]
    def parts(n, want): check(f'{n}: the parts', R[n]['parts'] == want, json.dumps(R[n]['parts'], ensure_ascii=False))
    def wings(n, want): check(f'{n}: the names of the wings', R[n]['wings'] == want, json.dumps(R[n]['wings'], ensure_ascii=False))
    def uses(n, p, want): check(f'{n}: what {p} uses', R[n]['out'].get(p) == want, json.dumps(R[n]['out'].get(p), ensure_ascii=False))
    r = R['component']; side = lambda i: [x.rsplit(' ', 1)[0] for x in r['parts'][i]]; wings('component', [['NotePanel', 'логика'], ['Что рисует', 'src/NotePanel.tsx']])
    check('component: logic on the left', all(x in side(0) and x not in side(1) for x in ['импорты', 'тип NotePanelProps', 'пропсы', 'хук useNotes', 'эффект keepPickedInView', 'функция pick']), r['parts'])
    check('component: markup on the right', all(x in side(1) and x not in side(0) for x in ['блок head', 'section', 'article']), r['parts'])
    check('component: exits, a block and elements on the right', [x.rsplit(' ', 1)[0] for x in r['parts'][1]][:4] == ['выход если error', 'выход если loading && !notes', 'блок head', 'section'], r['parts'][1])
    check('component: the elements have their own lines only, as in the mock-up', r['parts'][1][-4:] == ['article 106-116', 'footer 119-122', 'footer 123-124', 'Spinner 126-126'], r['parts'][1])
    check('component: the closing lines round them are in no part', r['free'] == [117, 118, 125, 127, 128, 129], r['free'])
    check('elsewhere no line is left out', all(not x['free'] for n, x in R.items() if n not in ('component', 'component, noted', 'a tag being typed')), {n: x['free'] for n, x in R.items() if x['free']})
    for n, tail, name in (('one line', 'export default NotePanel;\n', 'export default NotePanel;'), ('after a blank line', '\nexport default NotePanel;\n', 'export default NotePanel;'),
                          ('three lines', "NotePanel.displayName = 'Notes';\nNotePanel.b = 2;\nexport default memo(NotePanel);\n", "NotePanel.displayName = 'Notes';"),
                          ('a helper', '\nfunction tidy(s: string) {\n  return s.trim();\n}\n', 'function tidy(s: string) {'), ('four lines', 'NotePanel.a = 1;\n' * 4, 'NotePanel.a = 1;')):
        t = pg.evaluate(RUN, ['src/NotePanel.tsx', fix('NotePanel.tsx').rstrip('\n') + '\n' + tail]); own = [i for i, l in enumerate(tail.split('\n'), 130) if l]
        check(f'component, the end of the file, {n}: a card of its own on the right, the last element does not grow', t['parts'] == [r['parts'][0], r['parts'][1] + [f'{name} {own[0]}-{own[-1]}']], t['parts'][1][-2:])
        check(f'component, the end of the file, {n}: only the closing lines are in no part', t['free'] == r['free'], t['free'])
    t = pg.evaluate(RUN, ['src/NotePanel.tsx', fix('NotePanel.tsx').rstrip('\n').replace('shorten(note.title', 'tidy(note.title') + '\n\nfunction tidy(s: string) {\n  return s || EMPTY;\n}\n']); own = 'function tidy(s: string) {'
    check('component, the end of the file: the card has links both ways, as any part', t['out'].get(own) == ['PAGE, EMPTY:1'] and any(x.startswith(own + ':') for x in t['out']['article']), [t['out'].get(own), t['out']['article']])
    check('component: markup uses logic', any(x.startswith('pick:') for x in r['out']['article']), r['out'])
    wings('one class', [['TaskQueue', 'src/TaskQueue.ts'], ['TaskQueue', 'продолжение, 5 карточек']])
    check('one class: the halves are linked', R['one class']['cross'], R['one class']['out'])
    check('one class: tick uses isBusy, fields and run', [x.split(':')[0] for x in R['one class']['out']['tick']] == ['поля', 'isBusy', 'run'], R['one class']['out']['tick'])
    wings('two classes', [['TaskQueue', 'two.ts'], ['QueueReport', 'two.ts']])
    check('two classes: `this.` does not lead into the other class', not R['two classes']['cross'] and all(R['two classes']['inside']), [R['two classes']['inside'], R['two classes']['out']])
    parts('class without semicolons', [['импорты 0-0', 'поля 2-4', 'constructor 6-8'], ['load 10-14', 'clear 16-20']]); uses('class without semicolons', 'clear', ['поля:1', 'load:2'])
    parts('decorators', [['импорты 0-0', 'поля 2-8'], ['onClick 9-12', 'walk 13-15', 'show 16-19']]); uses('decorators', 'onClick', ['поля:2', 'show:2'])
    parts('decorators, no semicolons', [['импорты 0-0', 'поля 2-8'], ['onClick 9-12', 'walk 13-15', 'show 16-19']])
    parts('only functions', [['импорты 0-0', 'функция first 2-10'], ['тип Row 12-15', 'функция second 17-19', 'функция third 20-22']]); uses('only functions', 'third', ['first:1', 'Row:0'])
    parts('Go', [['импорты 0-5', 'тип Store 7-10', 'функция Store.Get 12-15'], ['функция Store.Print 17-20', 'функция main 22-26', 'функция help 28-30']])
    uses('Go', 'Store.Print', ['Store:0', 'Store.Get:1']); uses('Go', 'help', [])
    parts('unknown language', [['импорты 0-2'], ['файл 4-7']]); parts('unknown language, no imports', [['файл 0-5'], []]); parts('empty', [[], []])
    parts('a function after a class', [['импорты 0-1', 'поля 3-4', 'one 5-7'], ['two 8-11', 'функция after 13-17']])
    parts('a component without semicolons', [['импорты 0-0'], ['функция Box 2-8']])
    parts('comments at the end', [['импорты 0-0', 'поля 2-6'], ['run 7-9', 'поля 10-10', 'stop 11-14']]); uses('comments at the end', 'run', ['поля:1']); uses('comments at the end', 'stop', ['run:1'])
    parts('regular expressions', [['импорты 0-0', 'поля 2-5'], ['test 6-8', 'поля 9-9', 'half 10-13']]); uses('regular expressions', 'test', ['поля:1']); uses('regular expressions', 'half', ['test:1'])
    ids = lambda n: pg.evaluate("([p, t]) => slabSplit(t, p).flatMap(w => w.parts).filter(p => p.kind === 'fl').flatMap(p => p.ids)", list(CASES[n]))
    for n in ('comments at the end', 'regular expressions'): check(f'{n}: the names of the fields', ids(n) == ['a', 'b', 'c', 'late'], ids(n))
    for n in ('one class', 'component'): check(f'{n}: comments at the end of lines change nothing', all(R[n][k] == R[n + ', noted'][k] for k in ('wings', 'parts', 'out')), json.dumps(R[n + ', noted'], ensure_ascii=False)[:1500])
    parts('a long line', [['импорты 0-1'], ['файл 3-12']]); parts('a long line with an import', [['файл 0-0'], []])
    for n, t in (('statements', LONG), ('one word', 'a' * 20000), ('dashes', 'a-' * 10000), ('blanks', 'a' + ' ' * 20000 + 'b')):
        ms = pg.evaluate("t => { const m = []; for (let i = 0; i < 5; i++) { const a = performance.now(); slabSplit(t, 'x.tsx'); m.push(performance.now() - a); } return m.sort((a, b) => a - b)[2]; }", IMPORTS + SMALL + t)
        print(f'     a line of 20 000 characters, {n}: {ms:.1f} ms'); check(f'a long line, {n}: not slower than 20 ms', ms < 20, ms)
    big = (fix('NotePanel.tsx') + '\n' + fix('TaskQueue.ts') + '\n' + fix('QueueReport.ts')); one = '\n'.join([big] * 8)
    body = '\n'.join(l for k in range(24) for l in fix('TaskQueue.ts').split('\n')[13:-2]); cls = '\n'.join(fix('TaskQueue.ts').split('\n')[:13]) + '\n' + body + '\n}\n'
    np = fix('NotePanel.tsx').split('\n'); comp = '\n'.join(np[:103] + np[103:119] * 118 + np[119:])
    for n, path, t in (('samples one after another', 'x.tsx', one), ('one class', 'x.ts', cls), ('one component', 'x.tsx', comp), ('plain file', 'x.py', one)):
        ms, k = pg.evaluate("""([p, t]) => { const m = []; let w; for (let i = 0; i < 15; i++) { const a = performance.now(); w = slabSplit(t, p); m.push(performance.now() - a); } return [m.slice(4).sort((a, b) => a - b)[5], w[0].parts.length + w[1].parts.length]; }""", [path, t])
        print(f'     {n}: {len(t.splitlines())} lines, {k} parts, {ms:.1f} ms'); check(f'{n}: not slower than 150 ms', ms < 150, ms)
    w = pg.evaluate("""t => { const old = railParse, warn = console.warn, said = []; console.warn = (...a) => said.push(a.map(String).join(' ')); let n;
      try { railParse = () => noSuchName(); slabSplit(t, 'x.ts'); n = slabSplit(t, 'x.ts').flatMap(x => x.parts.map(p => p.name)); } finally { railParse = old; console.warn = warn; } return [said, n]; }""", IMPORTS + SMALL)
    check('a mistake in the code: one warning, then «импорты» and «файл»', len(w[0]) == 1 and 'noSuchName' in w[0][0] and w[1] == ['импорты', 'файл'], w)
    check('no console errors', not pg.errs, pg.errs)
done('slab_split')
