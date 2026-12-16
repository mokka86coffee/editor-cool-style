package main

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func tcRepo(t *testing.T) (home, repo string) {
	t.Helper()
	home, _ = filepath.EvalSymlinks(t.TempDir())
	repo = filepath.Join(home, "proj")
	for _, d := range []string{"src", "scripts", "My Docs", ".hidden", "web/js"} {
		if err := os.MkdirAll(filepath.Join(repo, filepath.FromSlash(d)), 0o755); err != nil {
			t.Fatal(err)
		}
	}
	for _, f := range []string{"server.go", "README.md"} {
		if err := os.WriteFile(filepath.Join(repo, f), []byte("x"), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	pj := `{"name":"p","scripts":{"build":"go build","test":"go test","bench":"x"}}`
	if err := os.WriteFile(filepath.Join(repo, "package.json"), []byte(pj), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, repo, "git", "init", "-q", "-b", "main")
	run(t, repo, "git", "config", "user.email", "a@b.c")
	run(t, repo, "git", "config", "user.name", "a")
	run(t, repo, "git", "add", "README.md")
	run(t, repo, "git", "commit", "-q", "-m", "one")
	run(t, repo, "git", "branch", "feature/x")
	run(t, repo, "git", "branch", "fix-1")
	// a remote-tracking branch without a remote to fetch from
	run(t, repo, "git", "update-ref", "refs/remotes/origin/main", "HEAD")
	run(t, repo, "git", "update-ref", "refs/remotes/origin/remote-only", "HEAD")
	run(t, repo, "git", "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
	return home, repo
}

func tcAsk(s *server, c *conn, root, cwd, word, kind string) []string {
	r := s.tcomplete(c, &request{Cwd: cwd, Word: word, Kind: kind}, root)
	return r["items"].([]string)
}

func TestTcomplete(t *testing.T) {
	home, repo := tcRepo(t)
	s := &server{home: home, root: repo, roots: map[string]bool{repo: true}}
	c := &conn{termCwd: repo, termRoot: repo}
	cwd := s.display(repo) // "~/proj", as the page has it
	cases := []struct {
		word, kind string
		want       []string
	}{
		{"sr", "path", []string{"src/"}},
		{"s", "path", []string{"scripts/", "server.go", "src/"}},
		{"s", "dir", []string{"scripts/", "src/"}},
		{"My", "path", []string{"My Docs/"}},
		{"web/", "path", []string{"web/js/"}},
		{".h", "path", []string{".hidden/"}},
		{"readme", "path", []string{"README.md"}}, // no exact case: the case is ignored
		{"~/pr", "path", []string{"~/proj/"}},
		{filepath.ToSlash(repo) + "/sr", "path", []string{filepath.ToSlash(repo) + "/src/"}},
		{"../pr", "path", []string{"../proj/"}},
		{"src/../sc", "path", []string{"src/../scripts/"}},
		{"~", "path", []string{"~/"}},
		{"zzz", "path", []string{}},
		{"", "branch", []string{"feature/x", "fix-1", "main", "origin/main", "origin/remote-only"}},
		{"f", "branch", []string{"feature/x", "fix-1"}},
		{"", "rbranch", []string{"feature/x", "fix-1", "main", "remote-only"}},
		{"b", "npm", []string{"bench", "build"}},
		{"", "npm", []string{"bench", "build", "test"}},
	}
	for _, k := range cases {
		if got := tcAsk(s, c, repo, cwd, k.word, k.kind); !reflect.DeepEqual(got, k.want) {
			t.Errorf("%s %q: got %q, want %q", k.kind, k.word, got, k.want)
		}
	}
	if r := s.tcomplete(c, &request{Kind: "root"}, repo); r["root"] != repo {
		t.Errorf("root: %v", r["root"])
	}
	// outside home and not the terminal's folder: nothing
	if got := tcAsk(s, c, repo, cwd, "/", "path"); len(got) != 0 {
		t.Errorf("outside home listed: %q", got)
	}
	if got := tcAsk(s, c, repo, "/", "", "path"); len(got) != 0 {
		t.Errorf("cwd outside home listed: %q", got)
	}
	// a folder that is not a repository, and one with no package.json: empty lists, no error
	_ = os.MkdirAll(filepath.Join(home, "other"), 0o755)
	if got := tcAsk(s, c, repo, "~/other", "", "branch"); len(got) != 0 {
		t.Errorf("branches outside a repository: %q", got)
	}
	if got := tcAsk(s, c, repo, cwd+"/src", "", "npm"); len(got) != 0 {
		t.Errorf("scripts with no package.json: %q", got)
	}
	// at most tcompleteMax names
	many := filepath.Join(repo, "many")
	for i := 0; i < 70; i++ {
		_ = os.MkdirAll(filepath.Join(many, "d"+string(rune('A'+i/26))+string(rune('a'+i%26))), 0o755)
	}
	if got := tcAsk(s, c, repo, cwd, "many/d", "path"); len(got) != tcompleteMax {
		t.Errorf("limit: %d names", len(got))
	}
}

// On Windows the page sends paths with either slash: both cut the word.
func TestTcompleteSplitWindows(t *testing.T) {
	for _, k := range [][3]string{
		{`src\co`, `src\`, "co"},
		{`C:\Users\me\Doc`, `C:\Users\me\`, "Doc"},
		{`a/b\c`, `a/b\`, "c"},
		{"plain", "", "plain"},
	} {
		if d, b := splitWord(k[0], `/\`); d != k[1] || b != k[2] {
			t.Errorf("%q: %q %q", k[0], d, b)
		}
	}
	if d, b := splitWord(`a\ b`, "/"); d != "" || b != `a\ b` {
		t.Errorf("unix: a backslash is not a separator: %q %q", d, b)
	}
	// the folder part joins with filepath, whatever the slash
	home, repo := tcRepo(t)
	s := &server{home: home, root: repo}
	c := &conn{termCwd: repo}
	if got := s.pathNames(repo, repo, "web"+string(filepath.Separator)+"j", false, "/"+string(filepath.Separator)); !reflect.DeepEqual(got, []string{"web" + string(filepath.Separator) + "js/"}) {
		t.Errorf("native separator: %q", got)
	}
	_ = c
}
