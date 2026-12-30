package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

// The services a project gets as soon as it is open, so that the first
// completion finds them ready. One row per kind of project: the package that
// tells it (its path in a folder, "" when not there) and the start of its
// service. A project of no kind here (Python, ...) starts nothing; gopls is
// started by the first .go file opened (gopls.go).
var projectServices = []struct {
	in   func(dir string) string
	warm func(root, found string)
}{
	{tsIn, tsWarm},     // node_modules/typescript/lib/tsserver.js → the TypeScript service, the project loaded
	{lintIn, lintWarm}, // node_modules/eslint → the ESLint host (diag.go), its ESLint made
}

// servicesOpen: root is the project now (opened, changed, a tab has entered
// it). The services of other roots stop; the ones of root start away from
// the request, and a running one is left as it is.
func servicesOpen(root string) {
	tsStopOther(root)
	lintStopOther(root)
	goStopOther(root)
	if root == "" {
		return
	}
	go func() {
		for _, ps := range projectServices {
			if found := packageBelow(root, ps.in); found != "" {
				ps.warm(root, found)
			}
		}
	}()
}

func isFile(p string) bool {
	st, err := os.Stat(p)
	return err == nil && st.Mode().IsRegular()
}

// packageBelow looks for a package of the project in root, then in the folders
// of root's first level that have a package.json. in gives the path of the
// package in one folder, "" when it is not there (tsIn, lintIn).
func packageBelow(root string, in func(dir string) string) string {
	if p := in(root); p != "" {
		return p
	}
	list, _ := os.ReadDir(root)
	for _, e := range list {
		if n := e.Name(); e.IsDir() && n != "node_modules" && !strings.HasPrefix(n, ".") {
			if dir := filepath.Join(root, n); isFile(filepath.Join(dir, "package.json")) {
				if p := in(dir); p != "" {
					return p
				}
			}
		}
	}
	return ""
}

// packageAbove looks for a package from the folder of file up to root.
func packageAbove(root, file string, in func(dir string) string) string {
	for dir := filepath.Dir(file); ; {
		if p := in(dir); p != "" {
			return p
		}
		parent := filepath.Dir(dir)
		if dir == root || parent == dir || !strings.HasPrefix(dir, root) {
			return ""
		}
		dir = parent
	}
}

// stopProc kills the process of a service and waits up to 3 s for it to be
// reaped (done is closed then); nothing when there is none (cmd nil).
func stopProc(cmd *exec.Cmd, done <-chan struct{}) {
	if cmd == nil {
		return
	}
	termKill(cmd, true)
	select {
	case <-done:
	case <-time.After(3 * time.Second):
	}
}

var tsSourceExt = map[string]bool{".ts": true, ".tsx": true, ".js": true, ".jsx": true}

// tsFirstSource is a source of the project in dir for the service to open:
// the first one in src/, app/, then dir, at most 3 folders deep and 2000
// entries looked at, node_modules and hidden folders left out.
func tsFirstSource(dir string) string {
	seen := 0
	for _, top := range []string{filepath.Join(dir, "src"), filepath.Join(dir, "app"), dir} {
		level := []string{top}
		for depth := 0; depth < 3 && len(level) > 0; depth++ {
			var next []string
			for _, d := range level {
				list, _ := os.ReadDir(d)
				for _, e := range list {
					if seen++; seen > 2000 {
						return ""
					}
					n := e.Name()
					switch {
					case e.IsDir():
						if n != "node_modules" && !strings.HasPrefix(n, ".") {
							next = append(next, filepath.Join(d, n))
						}
					case e.Type().IsRegular() && tsSourceExt[filepath.Ext(n)] && !strings.HasSuffix(n, ".d.ts"):
						return filepath.Join(d, n)
					}
				}
			}
			level = next
		}
	}
	return ""
}

// tsWarm starts the service of tsjs and has it load the project: it opens a
// source of the project in it. Nothing when the service is already up or
// root is no longer the project.
func tsWarm(root, tsjs string) {
	tsMu.Lock()
	if tsRoot != root {
		tsMu.Unlock()
		return
	}
	sv := tsAll[tsjs]
	if sv == nil {
		sv = &tsService{tsjs: tsjs, root: root}
		tsAll[tsjs] = sv
	}
	tsMu.Unlock()
	sv.mu.Lock()
	up := sv.cmd != nil || sv.launching
	sv.mu.Unlock()
	if up {
		return
	}
	file := tsFirstSource(filepath.Dir(filepath.Dir(filepath.Dir(filepath.Dir(tsjs)))))
	if file == "" {
		return
	}
	if st, err := os.Stat(file); err != nil || st.Size() > 4<<20 {
		return
	}
	b, err := os.ReadFile(file)
	if err != nil {
		return
	}
	sv.ask(file, string(b), true, "projectInfo", map[string]any{"file": file, "needFileNameList": false})
}
