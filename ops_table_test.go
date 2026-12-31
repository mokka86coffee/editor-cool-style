package main

import (
	"sort"
	"strings"
	"testing"
	"time"
)

// ---------- Р25: the table of commands says what the separate lists said ----------

// The lists as they were before the table, taken from the switch, slowOps and freeOps. A new command is added to wasAll and, when it runs
// git or another program, walks the folder or waits for the network, to wasSlow. Out of wasSlow on purpose: gitstage runs git, but its
// order matters; live, term and termopen start a program and answer at once.
const (
	wasAll = "branch chroot close coins coinssave commitkill complete completeApply def diag dirs fix fmt gitbranchdel gitchanges gitdiff gitfetch gitfind " +
		"githead gitlog gitmsg gitprep gitpush gitpushdel gitsheet gitshow gitstage hello importApply linehist linehistat live livestop meets meetssave open peek pocket " +
		"pocketsave prefs prefssave reqcurl reqs reqsend reqssave reqstop save search seen tasks taskssave tcomplete term termack terminput termkeys termkill termopen termsize tree"
	wasSlow = "branch complete completeApply def diag fix fmt gitbranchdel gitchanges gitdiff gitfetch gitfind githead gitlog gitprep gitpush " +
		"gitpushdel gitsheet gitshow importApply linehist linehistat peek reqsend search tcomplete tree"
	wasFree = "chroot close commitkill dirs hello livestop reqstop seen termack termkill"
	wasRepo = "gitbranchdel gitfetch gitpushdel gitstage save"
)

func TestCommandTable(t *testing.T) {
	var all, slow, free, repo []string
	for op, cmd := range commands {
		all = append(all, op)
		if cmd.turn == beside {
			slow = append(slow, op)
		}
		if cmd.place == anywhere {
			free = append(free, op)
		}
		if cmd.run == nil {
			t.Errorf("%s does nothing", op)
		}
	}
	for op := range repoOps {
		repo = append(repo, op)
	}
	for _, x := range []struct {
		what string
		got  []string
		want string
	}{{"all commands", all, wasAll}, {"beside", slow, wasSlow}, {"anywhere", free, wasFree}, {"repoOps", repo, wasRepo}} {
		sort.Strings(x.got)
		if got := strings.Join(x.got, " "); got != x.want {
			t.Errorf("%s\ngot  %s\nwant %s", x.what, got, x.want)
		}
	}
	watch := map[string]time.Duration{"hello": 0, "chroot": 0, "open": 0, "save": watchSettle, "close": 0}
	for op := range commands {
		got, ok := watchOps[op]
		want, in := watch[op]
		if got != want || ok != in {
			t.Errorf("watchOps[%s] = %v %v, want %v %v", op, got, ok, want, in)
		}
	}
}
