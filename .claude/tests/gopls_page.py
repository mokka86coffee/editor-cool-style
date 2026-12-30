# Go as TypeScript (gopls.go): the names box asks gopls as that of .ts asks tsserver, an import goes in with its name and out with it by one Cmd+Z; after a save the errors of a .go file mark their places in the line, as those of .ts do; fixed and saved: gone. A file changed
# on the disk is known to the next check. gopls starts with the first .go file, stops BEACON_GOPLS_IDLE after the last one is closed, and never goes to the
# network: every program of the server has a proxy of the test in its environment, and nobody may knock at it. No gopls, or BEACON_GOPLS=off: silence.
#   GOPLS=<path of gopls> GOCACHE=<a folder to keep> python3 .claude/tests/gopls_page.py
import re, socket, threading
from beacon_test import *

GOPLS = os.environ.get('GOPLS') or shutil.which('gopls') or os.path.expanduser('~/go/bin/gopls')
if not os.path.isfile(GOPLS): print('gopls_page: no gopls, skipped'); sys.exit(0)
need_ts('gopls_page')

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
USER = {'GOPRIVATE': 'example.test', 'GOPROXY': 'https://proxy.example.test,direct', 'HTTP_PROXY': PROXY, 'HTTPS_PROXY': PROXY, 'NO_PROXY': '', 'GIT_TERMINAL_PROMPT': '0'}

def procs(s):
    """[pid, parent, group, name] of the gopls the server s runs, and of what it runs itself."""
    rows = [l.split(None, 3) for l in subprocess.check_output(['ps', '-axo', 'pid=,ppid=,pgid=,comm='], text=True).splitlines()]
    top = [r for r in rows if r[1] == str(s.p.pid) and r[3].endswith('gopls')]
    return top, [r for r in rows if top and r[2] == top[0][0]]
def pid_of(s): t = procs(s)[0]; return int(t[0][0]) if t else 0
def until(f, t=10):
    end = time.time() + t
    while time.time() < end:
        r = f()
        if r: return r
        time.sleep(.05)
    return f()
def begin(files, **env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update({k: v for k, v in env.items()})
    try: d = project(files); return d, start(BIN, d, cwd=REPO)
    finally:
        for k, v in old.items(): os.environ.pop(k, None) if v is None else os.environ.update({k: v})

MARKS = """(() => { return [...new Set([...hl.querySelectorAll('.sp-u.error, .sp-line.error')].map(u => [...hl.children].indexOf(u.closest('.l')) + hlTop + 1))].sort((a, b) => a - b); })()"""
def marks(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"); return ev(pg, MARKS)
def msgs(pg): return ev(pg, "(cur.dg && cur.dg.all || []).map(m => [m.line, m.msg, m.sev, m.short])")
ANSWERED = "cur.dg && cur.dg.left === 0"
def put_save(pg, text, t=25):
    """Types the whole text, saves it and waits for both answers; gives the seconds from the key to the answers."""
    type_text(pg, text); pg.focus('#ta'); t0 = time.time(); pg.keyboard.press('Meta+s')
    wait(pg, "cur.dg && cur.dg.text === cur.saved && cur.saved === ta.value && " + ANSWERED, 'the answers', t); return time.time() - t0
def names(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => r()))"); return ev(pg, "CMP.open && !CMP.old ? CMP.items.map(x => x.w) : null")
def put(pg, before, after, word, t=8):
    """The file is `before` + `after`, the caret between; the last word of `before` is typed, with its dot. Waits for `word` in the box."""
    k = len(before) - len(re.search(r'\.?\w*$', before)[0]); u = len(before[:k].encode('utf-16-le')) // 2; key(pg, 'Escape', .05); ev(pg, 'ta.focus(); ta.select()'); pg.keyboard.insert_text(before[:k] + after)
    ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange({u}, {u}); ta.dispatchEvent(new Event('keyup')); }})()"); time.sleep(.1); pg.keyboard.type(before[k:], delay=30)
    if word is None: time.sleep(.8)
    else: until(lambda: word in (names(pg) or []), t)
    return names(pg)
def close_tab(pg, name): ev(pg, f"closeDoc(docs.get('{name}'))"); wait(pg, f"!docs.has('{name}')", 'the tab to close')

GOOD = 'package main\n\nfunc main() {\n\tvar n int = help()\n\t_ = n\n}\n'
BAD = GOOD.replace('help()', '"a"')
BIN = build()
GO = {'BEACON_GOPLS': GOPLS, 'GOPLSCACHE': os.path.join(TMP, 'goplscache'), 'BEACON_GOPLS_IDLE': '3s', **USER}
FILES = {'go.mod': 'module example.test/app\n\ngo 1.21\n', 'a.go': GOOD, 'b.go': 'package main\n\nfunc help() int { return 1 }\n',
         'side_windows.go': 'package main\n\nimport "syscall"\n\nvar _ = syscall.LoadDLL\n', 'x.ts': 'export const a = 1;\n', 'tsconfig.json': TSCONFIG}

with browser() as br:
    d, s = begin(FILES, **GO); link_ts(d)
    pg = page(br, s.url, OPS); ready(pg)
    open_file(pg, 'x.ts'); time.sleep(.6)
    check('only a .ts file open: no gopls', not pid_of(s))
    put_save(pg, "export const a: number = 'x';\n"); m = msgs(pg)
    check('.ts: the error as before', len(m) == 1 and 'not assignable' in m[0][1] and marks(pg) == [1], [m, marks(pg)])

    t0 = time.time(); open_file(pg, 'a.go'); check('a .go file opened: gopls runs', until(lambda: pid_of(s)))
    took = put_save(pg, BAD); print(f'  the first answer {took:.2f} s after the save, {time.time() - t0:.2f} s after the opening')
    m = msgs(pg); check('the error of the compiler is in the line', len(m) == 1 and m[0][0] == 4 and m[0][2] == 'error' and marks(pg) == [4], [m, marks(pg)])
    check('the count in the ring', ev(pg, "cur.dg.all.length") == 1)
    times = []
    for _ in range(3):
        times.append(put_save(pg, GOOD)); check('fixed and saved: gone', msgs(pg) == [] and marks(pg) == [], msgs(pg))
        put_save(pg, BAD); check('broken again: there', len(msgs(pg)) == 1, msgs(pg))
    print('  fixed → empty, s:', ' '.join(f'{x:.2f}' for x in times), '· rss of gopls, MB:', int(subprocess.check_output(['ps', '-o', 'rss=', '-p', str(pid_of(s))]).split()[0]) // 1024)
    pid = pid_of(s)
    ev(pg, "$('fmtBtn').click()")                                                              # «формат» off: the save leaves the imports as they are
    put_save(pg, GOOD + '\nfunc g() { fmt.Println() }\n'); check('a missing import: said, with no window of its own', [x[1] for x in msgs(pg)] == ['undefined: fmt'], msgs(pg))
    put_save(pg, 'package main\n\nfunc main() {\n\tx := (1\n}\n'); check('a syntax error: marked', len(msgs(pg)) >= 1 and len(marks(pg)) >= 1, [msgs(pg), marks(pg)])

    # every phrase of diag-short.js for Go, on the words of the live gopls
    put_save(pg, """package main

import "os"

type T struct{}

func f(a int, b string) int { return a }

func g() int {
}

func main() {
	var unused int
	var n int = "a"
	T{}.nope()
	f(1)
	f(1, "b", 3)
	f("x", "b")
	n = f(nope, "b")
	n = T{}
	_ = n
}
"""); short = [[x[0], x[3]] for x in msgs(pg)]; want = [[3, 'импорт <b>os</b> не используется'], [10, 'нет <b>return</b> в конце'], [13, '<b>unused</b> не используется'], [14, 'нужен <b>int</b>, а тут <b>string</b>'],
        [15, 'нет поля или метода <b>nope</b>'], [16, 'не хватает аргументов у <b>f</b>'], [17, 'лишние аргументы у <b>f</b>'], [18, 'аргумент: нужен <b>int</b>, а тут <b>string</b>'], [19, 'нет имени <b>nope</b>'], [20, 'нужен <b>int</b>, а тут <b>T</b>']]
    check('the short phrases', short == want, [x for x in msgs(pg) if [x[0], x[3]] not in want]); ev(pg, "$('fmtBtn').click()")

    # the disk: another program changes the neighbour, then the file itself
    put_save(pg, GOOD); open(os.path.join(d, 'b.go'), 'w').write('package main\n\nfunc help() string { return "" }\n')
    put_save(pg, GOOD + '// 1\n'); m = msgs(pg); check('b.go changed outside: a.go knows', len(m) == 1 and m[0][0] == 4, m)
    open(os.path.join(d, 'b.go'), 'w').write('package main\n\nfunc help() int { return 2 }\n')
    put_save(pg, GOOD + '// 2\n'); check('b.go put back: nothing', msgs(pg) == [], msgs(pg))
    open_file(pg, 'b.go'); open(os.path.join(d, 'a.go'), 'w').write('package main\n\nfunc main() { help(1) }\n')
    time.sleep(1); put_save(pg, 'package main\n\nfunc help(n int) int { return n }\n'); check('b.go saved: no error of its own', msgs(pg) == [], msgs(pg))
    open_file(pg, 'a.go'); wait(pg, "ta.value.includes('help(1)')", 'the text of the disk in the tab')
    put_save(pg, 'package main\n\nfunc main() { help(1) }\n\n'); check('a.go changed outside: its new text counts, not the old one', msgs(pg) == [], msgs(pg))
    open_file(pg, 'side_windows.go'); put_save(pg, FILES['side_windows.go'] + '\n'); check('a file for Windows: no false error', msgs(pg) == [], msgs(pg))
    check('one process for all of it', pid_of(s) == pid)

    envs = subprocess.check_output(['ps', 'eww', '-o', 'command=', '-p', str(pid)], text=True).split()
    last = {}
    for e in envs:
        k, eq, v = e.partition('=')
        if eq: last[k] = v
    check('the environment of gopls: closed to the network, with GOPRIVATE set', [last.get(k) for k in ('GOPRIVATE', 'GOPROXY', 'GONOPROXY', 'GOSUMDB', 'GO_TELEMETRY_CHILD')] == ['example.test', 'off', 'none', 'off', '2'], {k: v for k, v in last.items() if k.startswith('GO')})

    # the names box
    open_file(pg, 'a.go'); T = 'package main\n\ntype T struct{ Size, side int }\n\nfunc (T) Reset() {}\n\nfunc main() {\n\tx := T{}\n\t'; P = 'package main\n\nfunc main() {\n\t'; E = '\n}\n'
    n = put(pg, T + 'x.', E, 'Size'); check('a dot after a value: its fields and methods, no words of the file', sorted(n or []) == ['Reset', 'Size', 'side'], n)
    k = ev(pg, "[...$('cmp').querySelectorAll('.cp-i')].map(x => x.innerText.replace(/\\s+/g, ' ').trim())"); check('… each with what it is', sorted(k) == ['Reset method', 'Size prop', 'side prop'], k)
    pg.keyboard.type('Si'); time.sleep(.4); check('… `Si`: narrowed', (names(pg) or [''])[0] == 'Size', names(pg)); key(pg, 'Tab', .1); check('… Tab puts it in', text(pg) == T + 'x.Size' + E, text(pg))
    n = put(pg, P.replace('func', 'import "fmt"\n\nfunc', 1) + 'fmt.Pr', E, 'Println'); check('a dot after a package: its names', n and n[:3] == ['Print', 'Printf', 'Println'], n)
    n = put(pg, P + 'he', E, 'help'); check('a word with no dot: the function of the neighbour file', n and 'help' in n, n); key(pg, 'Enter', .1); check('… Enter puts it in, no import', text(pg) == P + 'help' + E, text(pg))
    n = put(pg, P + 'fmt.P', E, 'Println'); n0 = ops(pg, 'complete'); t0 = text(pg)
    for c in 'rintl': pg.keyboard.type(c); time.sleep(.25)
    n = names(pg); check('`fmt.P` → `fmt.Printl` with no import: Println, and the names with it inside', n and n[0] == 'Println' and 'Fprintln' in n, n)
    check('… one request for a letter, no more', ops(pg, 'complete') - n0 == 5, ops(pg, 'complete') - n0); time.sleep(1); check('… none at rest', ops(pg, 'complete') - n0 == 5)
    before = text(pg); key(pg, 'Tab', .05); ok = waits(pg, "ta.value.includes('import \"fmt\"')", 'the import'); t = text(pg)
    check('Tab: the name and its import', ok and t == P.replace('func', 'import "fmt"\n\nfunc', 1) + 'fmt.Println' + E, t)
    check('… the caret after the name', ev(pg, "ta.value.slice(0, ta.selectionStart).endsWith('fmt.Println')")); key(pg, 'Meta+z', .1); check('… one Cmd+Z takes both back', text(pg) == before, text(pg))
    C = 'package main\n\nfunc main() {\n\tx := struct{ Size int }{}\n\t_, _ = "я😀ё", '
    n = put(pg, C + 'x.', E, 'Size'); check('Cyrillic and an emoji before the caret: the place is right', n == ['Size'], n); key(pg, 'Tab', .1); check('… Tab puts it in', text(pg) == C + 'x.Size' + E, text(pg))
    B = 'package main\n\nimport (\n\t"os"\n\t"strings"\n)\n\nfunc main() {\n\t_, _ = os.Args, strings.ToUpper("я😀")\n\t'
    n = put(pg, B + 'fmt.Printl', E, 'Println'); until(lambda: (names(pg) or [''])[0] == 'Println', 4); key(pg, 'Tab', .05); waits(pg, "ta.value.includes('\"fmt\"')", 'the import')
    check('an import block is there: the new one goes into it', text(pg) == B.replace('\t"os"', '\t"fmt"\n\t"os"') + 'fmt.Println' + E, text(pg))
    put_save(pg, GOOD.replace('help()', 'help(1)')); check('and the errors after it: none', msgs(pg) == [], msgs(pg))
    ev(pg, """(() => { window.__ms = []; let t0 = 0; addEventListener('keydown', e => { if (e.key === '.') t0 = performance.now(); }, true);
      (function f() { if (t0 && CMP.open && !CMP.old && document.getElementById('cmp').classList.contains('on')) { __ms.push(Math.round(performance.now() - t0)); t0 = 0; } window.__raf = requestAnimationFrame(f); })(); })()""")
    for _ in range(5): put(pg, T + 'x.', E, 'Size')
    print('  the dot → the box on the screen, ms:', ev(pg, '__ms')); ev(pg, 'cancelAnimationFrame(__raf)'); key(pg, 'Escape'); put_save(pg, GOOD)

    # the last .go closed: a short return calls the stop off, then the process goes
    close_tab(pg, 'side_windows.go'); close_tab(pg, 'b.go'); time.sleep(3.6)
    check('one .go still open: gopls stays', pid_of(s) == pid)
    close_tab(pg, 'a.go'); time.sleep(1.5); open_file(pg, 'a.go'); time.sleep(2.5)
    check('closed and opened again: the same process', pid_of(s) == pid)
    close_tab(pg, 'a.go'); time.sleep(1); check('just closed: still there', pid_of(s) == pid)
    check('the last .go closed: gopls is gone', until(lambda: not pid_of(s), 6))
    open_file(pg, 'a.go'); check('a .go opened: a new one at once', until(lambda: pid_of(s) not in (0, pid), 4)); put_save(pg, BAD); check('and it answers', any(x[0] == 4 for x in msgs(pg)), msgs(pg))
    pid = pid_of(s); pg.close(); check('the tab closed: gopls is gone', until(lambda: not pid_of(s), 8))
    pg = page(br, s.url); ready(pg); open_file(pg, 'a.go'); check('runs again', until(lambda: pid_of(s))); pid = pid_of(s)
    check('no errors on the page', pg.errs == [], pg.errs); stop(s)
    check('the server stopped: gopls is gone', until(lambda: subprocess.run(['ps', '-p', str(pid)], capture_output=True).returncode != 0, 5)); pg.close()

    # the network: a module nobody has, a private one by the settings of the user
    r = subprocess.run(['go', 'list', '-m', 'example.test/none@v1.0.0'], cwd=d, env={**os.environ, **USER, 'GOPROXY': 'direct', 'GOFLAGS': '-mod=mod', 'GOMODCACHE': os.path.join(TMP, 'mod')}, capture_output=True, text=True)
    check('the trap works: go itself knocks at it', len(knocks) > 0, r.stderr); own = len(knocks)
    d, s = begin({'go.mod': 'module example.test/app\n\ngo 1.21\n\nrequire example.test/none v1.0.0\n', 'a.go': 'package main\n\nfunc main() {}\n'}, **GO)
    socks, look = [], [True]
    def sample():
        while look[0]:
            ids = [r[0] for r in procs(s)[1]]
            if ids: socks.extend(subprocess.run(['lsof', '-nP', '-a', '-p', ','.join(ids), '-i'], capture_output=True, text=True).stdout.splitlines()[1:]); look.append(len(ids))
            time.sleep(.05)
    th = threading.Thread(target=sample); th.start()
    pg = page(br, s.url); ready(pg); open_file(pg, 'a.go')
    took = put_save(pg, 'package main\n\nimport "example.test/none"\n\nfunc main() { none.Do() }\n'); time.sleep(3); look[0] = False; th.join()
    m = msgs(pg); check('a module that is not here: the error is at the import', any(x[0] == 3 and 'example.test/none' in x[1] for x in m) and marks(pg), m)
    print(f'  answered in {took:.2f} s, looked at the sockets {len(look) - 1} times')
    check('no connection of gopls or of its go', len(look) > 5 and socks == [] and len(knocks) == own, [len(look), socks[:3], knocks[own:][:3]])
    pg.close(); stop(s)

    for name, env in (('BEACON_GOPLS=off', {'BEACON_GOPLS': 'off'}), ('no gopls', {'BEACON_GOPLS': os.path.join(TMP, 'nowhere')})):
        d, s = begin(FILES, **{**GO, **env}); pg = page(br, s.url); ready(pg); open_file(pg, 'a.go'); took = put_save(pg, BAD)
        check(name + ': no process, no messages, no errors', not pid_of(s) and msgs(pg) == [] and marks(pg) == [] and pg.errs == [], [msgs(pg), pg.errs])
        w = GOOD + '\nfunc Printer() {}\n\nfunc g() {\n\t'; n = put(pg, w + 'fmt.Pr', '\n}\n', 'Printer', 2); check(name + ': the first dot already has the words of the file', n == ['Printer'], n)
        n = put(pg, w + 'Pri', '\n}\n', 'Printer', 2); check(name + ': a word too', n and 'Printer' in n and not pg.errs, [n, pg.errs])
        log = open(s.log).read(); check(name + ': the log', log.count('gopls:') == (0 if name.endswith('off') else 1), log[-300:]); pg.close(); stop(s)
trap.close()
done('gopls_page')
