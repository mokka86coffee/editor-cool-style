package main

import "runtime"

// winPrompt is the prompt of the cmd.exe of a terminal line (its PROMPT):
// cmd.exe prints "\r\n" and the prompt before it reads each line of its
// input, /q does not stop that. It is not empty (an empty PROMPT means the
// standard one) and holds termMark, so no output holds it.
const winPrompt = "\x1eP"

// termLead is what the scanner drops right before the end mark: on Windows the
// prompt before the line that prints the mark.
func termLead() []byte {
	if runtime.GOOS == "windows" {
		return []byte("\r\n" + winPrompt)
	}
	return nil
}

// winTermScript is how cmd.exe runs one terminal line: the arguments after
// "cmd.exe" and what cmd.exe then reads from its input.
//
// The line is the last thing of the /k command, so nothing after it can be
// taken into a "for ... do" or "if" body, a quote or a caret. /k keeps the
// same cmd.exe running (a "cd" in the line stays) and makes it read its input
// as typed commands: the line that prints the end mark
// <mark>exit code<mark>folder<mark>, then "exit". A line that leaves a "("
// block open ends with cmd.exe's error. A program in
// the line that reads its input (set /p, more, sort) gets these lines; then
// the command ends without the mark, with cmd.exe's own exit code.
//
// The hex part of the mark comes from the variable __bm, so neither the
// command line nor the input holds the whole mark.
func winTermScript(line, mark string) (args, input string) {
	m := mark[:1] + "!__bm!"
	args = `/d /v:on /q /s /k "chcp 65001>nul & set "__bm=` + mark[1:] + `" & ` + dropEndCaret(line) + `"`
	input = "echo " + m + "!errorlevel!" + m + "!cd!" + m + "\r\nexit\r\n"
	return args, input
}

// dropEndCaret removes a "^" that ends the line outside quotes: it would only
// escape the end of the line and could make cmd.exe join the next line of
// its input to this one.
func dropEndCaret(line string) string {
	quoted, escaped := false, false
	for i := 0; i < len(line); i++ {
		switch {
		case escaped:
			escaped = false
		case line[i] == '"':
			quoted = !quoted
		case line[i] == '^' && !quoted:
			escaped = true
		}
	}
	if escaped {
		return line[:len(line)-1]
	}
	return line
}
