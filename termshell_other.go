//go:build !darwin && !linux

package main

// There is no live shell here: each line gets a shell of its own (runSteps).

type shellSlot struct{}

func termMode() (mode, zsh string) { return "line", "" }

func shellClean(string) {}

func shellCloseAll() {}

func (s *server) termShell(*conn, *request, string, string, string) map[string]any {
	return fail("cannot start")
}

func (s *server) termOpen(*conn, *request, string) map[string]any {
	return map[string]any{"ok": true, "live": false}
}

func (c *conn) termInput(*request) map[string]any { return fail("no run") }

func (c *conn) termKeys(*request) map[string]any { return fail("no run") }

func (c *conn) termAck(*request) map[string]any { return map[string]any{"ok": true} }

func (c *conn) termSize(*request) map[string]any { return map[string]any{"ok": true} }

func (c *conn) closeShell() {}
