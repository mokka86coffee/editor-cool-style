# The journal of the commit window (cmWrite) and of the line-by-line terminal (tmWrite): one writer, tmLines in js/tools/terminal.js.
# Codes go out, one cut in halves waits for its rest, "\r" rewrites the line. What differs: the terminal keeps a line that ends with "\r"
# until its rest comes; the commit marks "$ …" lines and drops git's complaint about the editor. The expected rows and the digest over
# every cut were taken from the two writers there were before.
#   python3 .claude/tests/journal.py
import os, sys, hashlib, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

TEXT = ('$ git push\n\x1b[32mok\x1b[0m строка\r\n10%\r50%\r\x1b[K100%\nabc\rX\r\n\x1b]0;title\x07заголовок\x1b]8;;http://a\x1b\\ссылка\x01\x08\n\n'
        'error: There was a problem with the editor \'x\'.\nPlease supply the message using either -m or -F option.\nхвост\r\n20%\r40%')
RUN = '''chunks => {
  const out = {};
  for (const [name, box, write, reset] of [['tm', tmLog, tmWrite, () => { tm.line = null; tm.carry = ''; }], ['cm', cmOut, cmWrite, %s]]) {
    box.textContent = ''; reset(); for (const c of chunks) write(c);
    out[name] = [...box.children].map(e => [e._t, e.className]); box.textContent = ''; reset(); tm.fx.clear();
  }
  return out;
}''' % "() => { cmLog.line = null; cmLog.carry = ''; }"

CM_CR, DIGEST = ['a', '', '70%'], 'f331cf632fda1a03'
os.environ['BEACON_TERM'] = 'line'; binary = build()
with browser() as br:
    srv = start(binary, project({'a.ts': 'const a = 1;\n'})); pg = page(br, srv.url); ready(pg)
    whole = pg.evaluate(RUN, [TEXT])
    rows = ['$ git push', 'ok строка', '100%', 'X', 'заголовокссылка', '']
    git = ["error: There was a problem with the editor 'x'.", 'Please supply the message using either -m or -F option.']
    check('terminal: the rows', [t for t, _ in whole['tm']] == rows + git + ['хвост', '40%'], whole['tm'])
    check('commit: the same without the complaint of git', [t for t, _ in whole['cm']] == rows + ['хвост', '40%'], whole['cm'])
    check('"$ …" is marked in the commit only', [c for _, c in whole['tm'] if 'cmd' in c] == [] and [t for t, c in whole['cm'] if 'cmd' in c] == ['$ git push'], [whole['tm'][0], whole['cm'][0]])
    cr = pg.evaluate(RUN, ['a\n50%\r', '\n60%\r', '70%\r\n'])
    check('"50%\\r" at the end of a piece', [[t for t, _ in cr[k]] for k in ('tm', 'cm')] == [['a', '50%', '70%'], CM_CR], cr)
    many = [pg.evaluate(RUN, [TEXT[:i], TEXT[i:j], TEXT[j:]]) for i in range(0, len(TEXT), 3) for j in range(i, min(i + 12, len(TEXT)))]
    many.append(pg.evaluate(RUN, list(TEXT))); many.append(pg.evaluate(RUN, ['\n'.join(str(n) for n in range(40)), '\nend\n']))
    got = hashlib.sha256(json.dumps(many, ensure_ascii=False).encode()).hexdigest()[:16]
    check('every cut: as the two writers before', got == DIGEST, got)
    pg.close(); stop(srv)
done('journal')
