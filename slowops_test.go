package main

import "testing"

// ---------- D46: commands that can wait are answered off the read loop ----------

// Each of these runs git, walks the whole folder or reads a file, so on a big repository or
// a slow disk it takes seconds; on the read loop it would hold up every
// request sent after it on the same connection.
func TestSlowOpsHoldNothingUp(t *testing.T) {
	for _, op := range []string{"gitchanges", "gitshow", "gitdiff", "gitsheet", "branch", "tree", "githead", "peek"} {
		if !slowOps[op] {
			t.Errorf("%q is not in slowOps: it runs on the read loop and holds up what is asked next", op)
		}
	}
}
