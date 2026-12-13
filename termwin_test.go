package main

import (
	"strings"
	"testing"
)

// The line given to cmd.exe ends the /k command: nothing follows it there, and
// the end mark is printed by a line of the input.
func TestWinTermScript(t *testing.T) {
	mark := string(rune(termMark)) + "0123456789abcdef"
	for _, line := range []string{
		`for /L %i in (1,1,2000) do @echo line%i`,
		`if exist nope echo y`,
		`echo :)`,
		`echo (a`,
		`echo "unclosed`,
		`cd sub`,
		`cmd /c exit 3`,
		`echo a^&b "c d" %PATH:~0,0%x !y!`,
		`echo привет`,
	} {
		args, input := winTermScript(line, mark)
		if !strings.HasPrefix(args, `/d /v:on /q /s /k "`) || !strings.HasSuffix(args, ` & `+line+`"`) {
			t.Errorf("%q: args %q", line, args)
		}
		for _, s := range []string{args, input} {
			if strings.Contains(s, mark) {
				t.Errorf("%q: the whole mark is in %q", line, s)
			}
		}
		if strings.Contains(args, "echo "+mark[:1]) || strings.Contains(args, "errorlevel") {
			t.Errorf("%q: the mark is printed from the command line: %q", line, args)
		}
		m := mark[:1] + "!__bm!"
		if want := "echo " + m + "!errorlevel!" + m + "!cd!" + m + "\r\nexit\r\n"; input != want {
			t.Errorf("%q: input %q, want %q", line, input, want)
		}
	}
}

func TestDropEndCaret(t *testing.T) {
	for in, want := range map[string]string{
		`echo a^`:      `echo a`,
		`echo a^^`:     `echo a^^`,
		`echo a^^^`:    `echo a^^`,
		`echo "a^`:     `echo "a^`,
		`echo "a"^`:    `echo "a"`,
		`echo ^"a^`:    `echo ^"a`,
		`echo a^&b`:    `echo a^&b`,
		`^`:            ``,
		`echo a`:       `echo a`,
		`echo "x^" b^`: `echo "x^" b`,
	} {
		if got := dropEndCaret(in); got != want {
			t.Errorf("dropEndCaret(%q) = %q, want %q", in, got, want)
		}
	}
	if args, _ := winTermScript(`echo a^`, string(rune(termMark))+"00"); !strings.HasSuffix(args, ` & echo a"`) {
		t.Errorf("a caret at the end reaches cmd.exe: %q", args)
	}
}

// The "\r\n" and prompt cmd.exe prints before the line of the mark are not
// shown, however the output is split between reads; the prompts after the
// mark are held with it.
func TestTermScannerLead(t *testing.T) {
	mark := string(rune(termMark)) + "0123456789abcdef"
	lead := "\r\n" + winPrompt
	tail := mark + "3" + mark + `C:\x y` + mark + "\r\n" + lead
	for in, want := range map[string]string{
		"hello\r\n" + lead + tail:           "hello\r\n",
		lead + tail:                         "",
		winPrompt + tail:                    "",
		"a\r\nb\r\n\r\n" + lead + tail:      "a\r\nb\r\n\r\n",
		"no lead\r\n" + tail:                "no lead\r\n",
		"line\r\n" + strings.Repeat("x", 9): "line\r\n" + strings.Repeat("x", 9),
	} {
		for _, step := range []int{1, 2, 3, 7, len(in)} {
			sc := &termScanner{mark: []byte(mark), lead: []byte(lead)}
			var got []byte
			for i := 0; i < len(in); i += step {
				got = append(got, sc.feed([]byte(in[i:min(i+step, len(in))]))...)
			}
			got = append(got, sc.rest()...)
			if string(got) != want {
				t.Errorf("%q by %d: shown %q, want %q", in, step, got, want)
			}
			code, cwd, ok := sc.end()
			if strings.Contains(in, mark) && (!ok || code != 3 || cwd != `C:\x y`) {
				t.Errorf("%q by %d: end %d %q %v", in, step, code, cwd, ok)
			}
		}
	}
}
