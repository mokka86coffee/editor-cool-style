# Two revisions of web/js/editor/rail-parse.js side by side in one page, with no counters wrapped round the functions
# (scenarios.py and checks.py wrap every global function: a parser that calls a small function per character looks slower there than it is).
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/parse_ab.py <old revision> [<new revision>, default: the files on disk]
# Result: the ratio old/new of the median time of one railParse, the two taken in turns in the same minute (the ratio holds on a loaded machine,
# the milliseconds do not), and whether the two lists are the same.
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from beacon_test import *
F = 'web/js/editor/rail-parse.js'
def one(r, f): return subprocess.run(['git', 'show', f'{r}:{f}'], cwd=REPO, capture_output=True, text=True, check=True).stdout if r else open(os.path.join(REPO, f), encoding='utf-8').read()
def rev(r): return one(r, 'web/js/editor/languages.js') + '\n' + one(r, F)      # with languages.js: rxEnd
old = rev(sys.argv[1]); new = rev(sys.argv[2] if len(sys.argv) > 2 else None)
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
texts = [('ts, 3000 строк (как в сценариях)', src(375), 'ts'), ('js, web/js/editor/view.js × 8', open(os.path.join(REPO, 'web/js/editor/view.js'), encoding='utf-8').read() * 8, 'js'), ('go, term.go', open(os.path.join(REPO, 'term.go'), encoding='utf-8').read(), 'go')]
JS = """([a, b, text, ext]) => { const mk = s => new Function(s + '\\n;return railParse;')(), A = mk(a), B = mk(b), med = x => x.sort((p, q) => p - q)[x.length >> 1];
  const one = f => { const t = performance.now(); for (let i = 0; i < 5; i++) f(text, ext); return (performance.now() - t) / 5; };
  for (let i = 0; i < 30; i++) { A(text, ext); B(text, ext); }
  const ta = [], tb = []; for (let i = 0; i < 40; i++) { ta.push(one(A)); tb.push(one(B)); }
  return { old: med(ta), new: med(tb), same: JSON.stringify(A(text, ext).list) === JSON.stringify(B(text, ext).list), n: A(text, ext).list.length }; }"""
with browser() as br:
    pg = br.new_page(); pg.goto('about:blank')
    for label, text, ext in texts:
        r = pg.evaluate(JS, [old, new, text, ext]); print(f"{label}: {text.count(chr(10))} строк, блоков {r['n']}, списки {'одинаковы' if r['same'] else 'РАЗНЫЕ'}; старый/новый = {r['old'] / r['new']:.2f}  (мс*: {r['old']:.2f} → {r['new']:.2f})")
shutil.rmtree(TMP, ignore_errors=True)
