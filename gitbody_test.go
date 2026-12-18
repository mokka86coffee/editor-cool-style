package main

import (
	"strings"
	"testing"
	"unicode/utf8"
)

func TestGitShowBody(t *testing.T) {
	dir := t.TempDir()
	run(t, dir, "git", "init", "-q")
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	run(t, dir, "git", "commit", "-q", "--allow-empty", "-m", "subject", "-m", "first paragraph", "-m", "second paragraph")
	head := func() string {
		out, err := git(dir, "rev-parse", "HEAD")
		if err != nil {
			t.Fatal(err)
		}
		return strings.TrimSpace(string(out))
	}
	r := gitShow(dir, head())
	if r["body"] != "first paragraph\n\nsecond paragraph" {
		t.Fatalf("body = %q", r["body"])
	}
	run(t, dir, "git", "commit", "-q", "--allow-empty", "-m", "only subject")
	if b, ok := gitShow(dir, head())["body"]; ok {
		t.Fatalf("body present: %q", b)
	}
	if b := commitBody("s\n\n" + "a" + strings.Repeat("я", 3000)); len(b) > maxBody || !utf8.ValidString(b) || len(b) < maxBody-2 {
		t.Fatalf("cap: %d", len(b))
	}
}

func TestGitShowDropsCoAuthors(t *testing.T) {
	dir := t.TempDir()
	run(t, dir, "git", "init", "-q")
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	show := func(msg string) map[string]any {
		run(t, dir, "git", "commit", "-q", "--allow-empty", "--cleanup=verbatim", "-m", msg)
		out, err := git(dir, "rev-parse", "HEAD")
		if err != nil {
			t.Fatal(err)
		}
		return gitShow(dir, strings.TrimSpace(string(out)))
	}
	r := show("s\n\nCo-Authored-By: X <x@y>\n  co-authored-by: Y <y@z>\n")
	if b, ok := r["body"]; ok {
		t.Fatalf("body present: %q", b)
	}
	if r["msg"] != "s" {
		t.Fatalf("msg = %q", r["msg"])
	}
	r = show("s\n\ntext Co-Authored-By: kept\n\nCO-AUTHORED-BY: Z <z@z>\nSigned-off-by: A <a@a>\n\nCo-Authored-By: X <x@y>\n")
	want := "text Co-Authored-By: kept\n\nSigned-off-by: A <a@a>"
	if r["body"] != want {
		t.Fatalf("body = %q", r["body"])
	}
	if r["msg"] != "s\n\n"+want {
		t.Fatalf("msg = %q", r["msg"])
	}
}
