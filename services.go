package main

import (
	"os"
	"path/filepath"
	"strings"
)

// The services a project gets as soon as it is open, so that the first
// completion finds them ready. One row per kind of project: the sign that
// tells it (a path, "" when the project is not of the kind) and the start of
// its service. A project of no kind here (Go, Python, ...) starts nothing.
var projectServices = []struct {
	sign func(root string) string
	warm func(root, found string)
}{
	{tsSign, tsWarm},     // node_modules/typescript/lib/tsserver.js → the TypeScript service, the project loaded
	{lintSign, lintWarm}, // node_modules/eslint → the ESLint host (diag.go), its ESLint made
}

// servicesOpen: root is the project now (opened, changed, a tab has entered
// it). The services of other roots stop; the ones of root start away from
// the request, and a running one is left as it is.
func servicesOpen(root string) {
	tsStopOther(root)
	lintStopOther(root)
	if root == "" {
		return
	}
	go func() {
		for _, ps := range projectServices {
			if found := ps.sign(root); found != "" {
				ps.warm(root, found)
			}
		}
	}()
}

func isFile(p string) bool {
	st, err := os.Stat(p)
	return err == nil && st.Mode().IsRegular()
}

// tsSign gives the tsserver.js of root, or of a folder of root's first level
// that has a package.json; "" when there is none.
func tsSign(root string) string {
	ts := func(dir string) string { return filepath.Join(dir, "node_modules", "typescript", "lib", "tsserver.js") }
	if p := ts(root); isFile(p) {
		return p
	}
	list, _ := os.ReadDir(root)
	for _, e := range list {
		if n := e.Name(); e.IsDir() && n != "node_modules" && !strings.HasPrefix(n, ".") {
			if dir := filepath.Join(root, n); isFile(filepath.Join(dir, "package.json")) && isFile(ts(dir)) {
				return ts(dir)
			}
		}
	}
	return ""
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
