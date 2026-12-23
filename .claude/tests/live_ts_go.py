# Live on TypeScript, then Go, then TypeScript again; in Go the output of fmt.Print* is seen at its line without «//?» (Н2).
#   python3 .claude/tests/live_ts_go.py [binary]      (no binary: build this tree; TypeScript: the one of VS Code / Cursor or BEACON_TYPESCRIPT)
import os, sys, tempfile, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
GO = '''package main

import "fmt"

// one `odd backtick in a comment
func half(n int) (int, error) {
	h := n / 2 //?
	fmt.Println("half of", n)
	return h, nil
}

func main() {
	fmt.Println(1 + 2)
	fmt.Println("marked") //?
	x := 5
	x * 2 //?
	raw := `first
	fmt.Println("in the raw string")
last`
	len(raw) //?
	fmt.Println(half(8))
	fmt.Printf("%d%%|%s\\n", 7, "a // b; `c`")
	fmt.Print("no newline")
	fmt.Println("one\\ntwo")
	fmt.Println("commented") // a note (as before: nothing shown)
	fmt.Println(half(20)) //?
}
'''
# lines that are not one whole call are left alone: nothing shown at them, and the program still builds and runs
SKIP = '''package main

import (
	"fmt"
	"os"
)

func main() {
	done := make(chan bool)
	defer fmt.Println("deferred")
	go fmt.Println("in a goroutine")
	go func() { fmt.Println("inline func"); done <- true }()
	<-done
	if len(os.Args) > 0 { fmt.Println("inline if") }
	fmt.Println(
		"several",
		"lines",
	)
	fmt.Fprintln(os.Stdout, "to a writer")
	// fmt.Println("commented out")
	fmt.Println("end")
}
'''
# `fmt` that is not the standard package: the file runs as it is
OWN = '''package main

import "fmt"

type quiet struct{}

func (quiet) Println(a ...interface{}) {}

func show(fmt quiet) {
	fmt.Println("own")
}

func main() {
	show(quiet{})
	x := 3
	x //?
	fmt.Sprint()
}
'''
ALIAS = 'package main\n\nimport fmt "log"\n\nfunc main() {\n\tfmt.Println("log")\n\tx := 3\n\tx //?\n}\n'
LOOP = 'package main\n\nimport (\n\t"fmt"\n\t"strings"\n)\n\nfunc main() {\n\tfor i := 0; i < 100000; i++ {\n\t\tfmt.Println("n", i)\n\t}\n\tfmt.Println(strings.Repeat("я", 5<<20))\n\tfmt.Println("after")\n}\n'
RAW = len('first\n\tfmt.Println("in the raw string")\nlast')
def at(s): return next(i for i, l in enumerate(GO.split('\n'), 1) if s in l)
WANT = {at('1 + 2'): ['3'], at('"marked"'): ['marked'], at('x * 2'): ['10'], at('len(raw)'): [str(RAW)], at('h := n'): ['4', '10'], at('"half of"'): ['half of 8', 'half of 20'],
        at('half(8)'): ['4 <nil>'], at('Printf'): ['7%|a // b; `c`'], at('no newline'): ['no newline'], at('two")'): ['one', 'two']}
ITEMS = "(l => l ? Object.fromEntries([...l.items].map(([n, a]) => [n, a.map(i => i.text)])) : {})(cur && cur.lv)"
def items(pg): return {int(k): v for k, v in ev(pg, ITEMS).items()}
def ran(pg, what): return waits(pg, lambda s: (lambda l: l['on'] and not l['busy'] and l['items'] > 0)(live_state(pg)), what, 60)
def toggle(pg): pg.focus('#ta'); key(pg, 'Alt+l')

with browser() as br:
    d = project({'go.mod': 'module t\n\ngo 1.20\n', 'main.go': GO, 'a.ts': 'const a: number = 1 + 2;\na //?\n', 'crlf/main.go': '', 'skip/skip.go': SKIP, 'own/own.go': OWN, 'alias/alias.go': ALIAS, 'loop/loop.go': LOOP}, git=True)
    crlf = 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("crlf")\n\tfmt.Println("marked") //?\n}\n'.replace('\n', '\r\n').encode()
    open(os.path.join(d, 'crlf', 'main.go'), 'wb').write(crlf)
    srv = start(binary, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)

    open_file(pg, 'a.ts'); toggle(pg); ok = ran(pg, 'a.ts Live')
    check('1 TypeScript', ok and items(pg) == {2: ['3']}, items(pg))
    open_file(pg, 'main.go'); toggle(pg); ran(pg, 'main.go Live'); got = items(pg)
    for n, v in WANT.items(): check(f'2 Go, line {n}: {GO.split(chr(10))[n - 1].strip()[:40]}', got.get(n) == v, (got.get(n), v))
    check('3 Go: nothing at the lines inside the raw string, no service text anywhere', at('in the raw') not in got and '@@' not in str(got), got)
    check('4 the file on disk is as it was', open(os.path.join(d, 'main.go'), encoding='utf-8').read() == GO)
    open_file(pg, 'crlf/main.go'); toggle(pg); ran(pg, 'the CRLF file')
    check('5 Go with CRLF line ends: seen with the mark and without', items(pg) == {6: ['crlf'], 7: ['marked']}, items(pg))
    check('6 the CRLF file on disk is as it was', open(os.path.join(d, 'crlf', 'main.go'), 'rb').read() == crlf)
    open_file(pg, 'skip/skip.go'); toggle(pg); ran(pg, 'skip.go')
    check('6b defer, go, inline if, several lines, Fprintln, a commented line: left alone, the run is whole', items(pg) == {21: ['end']}, items(pg))
    open_file(pg, 'own/own.go'); toggle(pg); ran(pg, 'own.go')
    check('6c a parameter called fmt: the file builds and runs', items(pg) == {16: ['3']}, items(pg))
    open_file(pg, 'alias/alias.go'); toggle(pg); ran(pg, 'alias.go'); got = items(pg)
    check('6d import fmt "log": the file builds and runs', got.get(8) == ['3'] and 'undefined' not in str(got), got)
    open_file(pg, 'loop/loop.go'); toggle(pg); ok = ran(pg, 'loop.go'); got = items(pg); t0 = time.time(); ev(pg, '1'); quick = time.time() - t0 < 1
    n = len(got.get(10, []))
    check('6e 100 000 prints: few events, the last values kept, the rest counted; the run ends, the page answers', ok and quick and n <= 210 and got[10][-1] == 'n 99999' and 'ещё' in str(got[10]), (ok, quick, n, got.get(10, [])[-6:]))
    check('6f a text of 10 MB is cut and does not break the run', len((got.get(12) or [''])[0]) in range(100, 5000) and got.get(13) == ['after'], (len((got.get(12) or [''])[0]), got.get(13)))
    # Go saved and TypeScript right after it: the Go run is cut off, nothing of it gets into a.ts
    open_file(pg, 'main.go'); toggle(pg); pg.focus('#ta'); key(pg, 'Meta+s', .2)
    open_file(pg, 'a.ts'); toggle(pg); pg.focus('#ta'); pg.keyboard.press('Control+End'); pg.keyboard.type(' '); save(pg); ok = ran(pg, 'a.ts after Go')
    time.sleep(1); check('6g Go saved, then TypeScript at once', ok and items(pg) == {2: ['3']}, items(pg)); toggle(pg)
    open_file(pg, 'a.ts'); toggle(pg); ran(pg, 'a.ts Live again'); save(pg); ok = ran(pg, 'a.ts after the save')
    check('7 TypeScript again, saved', ok and items(pg) == {2: ['3']}, items(pg))
    check('8 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('live ts go')
