# Imports on save in a .go file (fix.go: fix → gopls.go: goImports): what .ts has on Cmd+S. The unused import is out, the missing one is in, then gofmt, all
# in one answer and one Cmd+Z. A syntax error, no gopls, BEACON_GOPLS=off, a gopls that does not answer within 2 s: the file is saved as typed (formatted when
# it can be), with no message about gopls. A name two packages have: gopls picks one itself, nobody is asked. Nothing goes to the network.
#   GOPLS=<path of gopls> GOCACHE=<a folder to keep> python3 .claude/tests/gopls_save.py
import json, re, signal, socket, threading
from beacon_test import *

GOPLS = os.environ.get('GOPLS') or shutil.which('gopls') or os.path.expanduser('~/go/bin/gopls')
if not os.path.isfile(GOPLS): print('gopls_save: no gopls, skipped'); sys.exit(0)

knocks = []                                                                                   # the first line of every connection to the trap
trap = socket.socket(); trap.bind(('127.0.0.1', 0)); trap.listen(50)
def serve():
    while True:
        try: c, _ = trap.accept()
        except OSError: return
        c.settimeout(2)
        try: knocks.append(c.recv(200).split(b'\r\n')[0].decode('latin1'))
        except OSError: knocks.append('?')
        c.close()
threading.Thread(target=serve, daemon=True).start()
PROXY = 'http://127.0.0.1:%d' % trap.getsockname()[1]
GO = {'BEACON_GOPLS': GOPLS, 'GOPLSCACHE': os.path.join(TMP, 'goplscache'), 'GOPRIVATE': 'example.test', 'GOPROXY': 'https://proxy.example.test,direct',
      'HTTP_PROXY': PROXY, 'HTTPS_PROXY': PROXY, 'NO_PROXY': '', 'GIT_TERMINAL_PROMPT': '0'}

def pid_of(s):
    rows = [l.split(None, 2) for l in subprocess.check_output(['ps', '-axo', 'pid=,ppid=,comm='], text=True).splitlines()]
    return next((int(r[0]) for r in rows if r[1] == str(s.p.pid) and r[2].endswith('gopls')), 0)
def begin(files, **env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try: d = project(files); return d, start(BIN, d, cwd=REPO)
    finally:
        for k, v in old.items(): os.environ.pop(k, None) if v is None else os.environ.update({k: v})
def put_save(pg, body, caret=None):
    """Types the whole text, puts the caret before the word `caret`, saves; gives the ms from the key to the text on the disk."""
    type_text(pg, body); pg.focus('#ta')
    if caret: ev(pg, f"(() => {{ const i = ta.value.indexOf({json.dumps(caret)}); ta.setSelectionRange(i, i); }})()")
    ev(pg, """(() => { window.__t1 = 0; addEventListener('keydown', function h(e) { if (e.key !== 's') return; removeEventListener('keydown', h, true); window.__t0 = performance.now();
      setTimeout(function f() { if (!cur.dirty && !cur.fmting && cur.saved === ta.value) __t1 = performance.now(); else setTimeout(f, 2); }, 0); }, true); })()""")
    pg.keyboard.press('Meta+s')
    wait(pg, '__t1 > 0', 'the save', 15); wait(pg, '!cur.dirty && cur.saved === ta.value', 'the text on the disk', 15)
    return ev(pg, 'Math.round(__t1 - __t0)')
def fix(pg, body, name='a.go'): return pg.evaluate("([p, t]) => call('fix', { path: p, text: t }).catch(e => ({ err: e.message }))", [name, body])
def states(r): return [[x['step'], x['state']] for x in r.get('steps', [])]

GOOD = 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("я😀")\n}\n'
UNUSED = GOOD.replace('import "fmt"', 'import (\n\t"fmt"\n\t"os"\n)')
MISSING = GOOD.replace('import "fmt"\n\n', '')
BOTH = MISSING.replace('func main', 'import "os"\n\nfunc main')
SYNTAX = 'package main\n\nimport "os"\n\nfunc main() {\n\tx := (1\n}\n'
FILES = {'go.mod': 'module example.test/app\n\ngo 1.21\n', 'a.go': GOOD, 'near/near.go': 'package near\n\nfunc Do() {}\n', 'x.ts': 'export const a = 1;\n'}
BIN = build()

with browser() as br:
    d, s = begin(FILES, **GO); disk = lambda: open(os.path.join(d, 'a.go')).read()
    pg = page(br, s.url, OPS); ready(pg); open_file(pg, 'a.go')
    end = time.time() + 30
    while time.time() < end and states(fix(pg, GOOD))[:1] != [['imports', 'same']]: time.sleep(.2)
    r = fix(pg, GOOD); check('nothing to fix: the same text, two steps', r.get('same') is True and states(r) == [['imports', 'same'], ['format', 'same']], r)

    base = ops(pg, 'fix'); fmt0 = ops(pg, 'fmt'); put_save(pg, UNUSED, 'main()')
    t = text(pg); check('the unused import is out, on the disk too', '"os"' not in t and '"fmt"' in t and disk() == t, repr(t))
    check('one `fix`, no `fmt`', [ops(pg, 'fix') - base, ops(pg, 'fmt') - fmt0] == [1, 0], [ops(pg, 'fix') - base, ops(pg, 'fmt') - fmt0])
    check('… the caret before the same word', ev(pg, "ta.value.slice(ta.selectionStart).startsWith('main()')"), ev(pg, 'ta.selectionStart'))
    key(pg, 'Meta+z', .2); check('… one Cmd+Z: the text as typed', text(pg) == UNUSED, repr(text(pg)))
    put_save(pg, MISSING, 'Println'); check('the missing import is in', text(pg) == GOOD == disk(), repr(text(pg)))
    check('… the caret before the same word', ev(pg, "ta.value.slice(ta.selectionStart).startsWith('Println')"), ev(pg, 'ta.selectionStart'))
    key(pg, 'Meta+z', .2); check('… one Cmd+Z', text(pg) == MISSING, repr(text(pg)))
    crooked = BOTH.replace('\tfmt', '  fmt'); put_save(pg, crooked); check('both at once, and gofmt', text(pg) == GOOD == disk(), repr(text(pg)))
    key(pg, 'Meta+z', .2); check('… one Cmd+Z takes back all of it', text(pg) == crooked, repr(text(pg)))
    put_save(pg, 'package main\n\nfunc main() { near.Do() }\n'); check('a package of the project itself', 'import "example.test/app/near"' in text(pg), repr(text(pg)))
    funcs = ''.join(f'\nfunc f{i}() {{}}\n' for i in range(200)); put_save(pg, UNUSED + funcs, 'f150()')
    check('a long file: the caret at the same function', ev(pg, "ta.value.slice(ta.selectionStart).startsWith('f150()')") and '"os"' not in text(pg))

    r = fix(pg, SYNTAX); check('a syntax error: an error, no text', bool(r.get('err')) and 'text' not in r, r)
    put_save(pg, SYNTAX); check('… the file is saved as typed', text(pg) == SYNTAX == disk(), [repr(text(pg)), repr(disk())])
    put_save(pg, 'package main\n\nfunc main() { _ = template.New("a") }\n'); t = text(pg); m = re.search(r'import "(.*)"', t)
    check('a name of two packages: gopls has picked one', m and m[1].endswith('/template') and t == disk(), repr(t)); print('  template →', m and m[1])
    check('… nobody is asked', not ev(pg, "(FIX_ASK.get(cur.path) || []).length"))
    put_save(pg, 'package main\n\nfunc main() { nosuchpkg.Do() }\n'); t = text(pg)
    check('a package nobody has: left as it is', 'import' not in t and 'nosuchpkg.Do()' in t and disk() == t, repr(t)); time.sleep(.5); check('… nothing went to the network', knocks == [], knocks[:3])

    ev(pg, "$('fmtBtn').click()"); base = ops(pg, 'fix'); put_save(pg, BOTH); check('«формат» off: as typed, no `fix`', text(pg) == BOTH == disk() and ops(pg, 'fix') == base); ev(pg, "$('fmtBtn').click()")
    put_save(pg, GOOD); time.sleep(1)
    print('  Cmd+S → saved, ms: nothing to fix', [put_save(pg, GOOD + f'// {i}\n') for i in range(5)], '· both imports', [put_save(pg, BOTH + f'// {i}\n') for i in range(5)])
    print('  steps, ms:', [[x['step'], x['ms']] for x in fix(pg, BOTH)['steps']])

    pid = pid_of(s); hung = BOTH + '\n// hung\n'; os.kill(pid, signal.SIGSTOP)                    # the gopls of this very server
    try: ms = put_save(pg, hung); check('gopls does not answer: saved after the 2 s, the imports as typed', text(pg) == hung == disk() and 1900 < ms < 4000, [ms, repr(text(pg))])
    finally: os.kill(pid, signal.SIGCONT)
    time.sleep(.5); put_save(pg, BOTH); check('… it answers again: fixed', text(pg) == GOOD == disk(), repr(text(pg)))
    n = ops(pg, 'fix'); time.sleep(2); check('at rest: no `fix`', ops(pg, 'fix') == n)
    r = fix(pg, "export const a = 1;\n", 'x.ts'); check('.ts: its own steps', [x[0] for x in states(r)] == ['imports', 'missing', 'eslint', 'format'], r)
    slow = "fmtSlow([{ step: 'format', state: 'changed', ms: 2000 }], '%s')"
    check('a slow format names gofmt for .go, prettier for .ts', 'gofmt' in ev(pg, slow % 'a.go') and 'prettier' in ev(pg, slow % 'x.ts'))
    check('a clean console', pg.errs == [], pg.errs); pg.close(); stop(s)

    for name, env in (('BEACON_GOPLS=off', {'BEACON_GOPLS': 'off'}), ('no gopls', {'BEACON_GOPLS': os.path.join(TMP, 'nowhere')})):
        d, s = begin(FILES, **{**GO, **env}); pg = page(br, s.url); ready(pg); open_file(pg, 'a.go'); time.sleep(.5)
        ms = put_save(pg, BOTH); check(name + ': saved as it is', text(pg) == BOTH == disk() and not pid_of(s), repr(text(pg)))
        check(name + ': no message', 'gopls' not in ev(pg, 'document.body.innerText') and pg.errs == [], pg.errs); print(f'  {name}: Cmd+S → saved {ms} ms'); pg.close(); stop(s)
trap.close()
done('gopls_save')
