package main

// Every external program the server starts for the user (a terminal command,
// a commit or push step, a Live run) gets a process group of its own through
// startGroup, and endGroup lets it go once it has been waited for. While a
// group is running, the guard knows it: "beacon guard" is a small process
// that the server starts once, in a session of its own, with the read end of
// a pipe as its standard input; the only write end is held by the server.
// The server writes "+<pgid>" when a group starts and "-<pgid>" when it is
// over. When the server is gone in any way (Ctrl+C, its window closed,
// SIGKILL, a crash) the pipe reaches end of file and the guard stops every
// group still listed, then exits. A group that has been let go is never
// touched: what the user put in the background on purpose ("sleep 300 &")
// outlives the command line and the server.
//
// A process group id is the pid of its leader, the program the server
// started. It is listed only from Start until Wait has returned: until then
// the leader is either running or a zombie not yet reaped, and in both cases
// its pid, and with it the group id, cannot be given to another process. The
// "-" line is written right after Wait returns, so a reused id could only be
// hit if the server died in that instant and the system handed the same pid
// to a new group leader before the guard read end of file.

import (
	"bufio"
	"log"
	"os"
	"os/exec"
	"os/signal"
	"strconv"
	"sync"
	"syscall"
	"time"
)

var (
	guardOnce sync.Once
	guardMu   sync.Mutex
	guardW    *os.File   // the write end of the guard's pipe; nil: no guard
	groupMu   sync.Mutex // a late kill (lateKill) and the end of a group (endGroup) do not overlap
)

// guardSend tells the guard about one group; the guard is started the first
// time it is needed.
func guardSend(line string) {
	guardOnce.Do(func() { guardW = guardSpawn() })
	guardMu.Lock()
	defer guardMu.Unlock()
	if guardW == nil {
		return
	}
	_ = guardW.SetWriteDeadline(time.Now().Add(time.Second)) // a stopped guard must not hang the start of a command
	if _, err := guardW.Write([]byte(line + "\n")); err != nil {
		log.Printf("guard: %v; processes may outlive a crash of the server", err)
		guardW.Close()
		guardW = nil
	}
}

// startGroup starts cmd as the leader of a process group of its own, so that
// it can be stopped together with everything it started, by the server
// (termKill, termKillAll) or, if the server is gone, by the guard.
func startGroup(cmd *exec.Cmd) error {
	if cmd.SysProcAttr == nil {
		termPrepare(cmd)
	}
	if err := cmd.Start(); err != nil {
		return err
	}
	termLive.Store(cmd, true)
	guardSend("+" + strconv.Itoa(cmd.Process.Pid))
	return nil
}

// endGroup lets go of a group started by startGroup; called right after its
// Wait has returned.
func endGroup(cmd *exec.Cmd) {
	groupMu.Lock()
	termLive.Delete(cmd)
	groupMu.Unlock()
	guardSend("-" + strconv.Itoa(cmd.Process.Pid))
}

// lateKill is the SIGKILL that follows a Ctrl+C that was not enough. It goes
// only to a group that is still listed and whose leader has not been waited
// for: once Wait has reaped the leader, its pid may belong to someone else
// (signal 0 answers os.ErrProcessDone then). On Windows the first stop is
// already a hard one, and signal 0 is not supported there: nothing is done.
func lateKill(cmd *exec.Cmd) {
	groupMu.Lock()
	defer groupMu.Unlock()
	if _, listed := termLive.Load(cmd); listed && cmd.Process.Signal(syscall.Signal(0)) == nil {
		termKill(cmd, true)
	}
}

// guardMain is "beacon guard": it keeps the list of running groups and stops
// those still listed when the server is gone. Signals meant for the server
// (Ctrl+C in its window, the window closed) do not end it: only the end of
// its standard input does.
func guardMain() int {
	signal.Ignore(os.Interrupt, syscall.SIGTERM, syscall.SIGHUP)
	groups := map[int]bool{}
	sc := bufio.NewScanner(os.Stdin)
	for sc.Scan() {
		l := sc.Text()
		if len(l) < 2 {
			continue
		}
		n, err := strconv.Atoi(l[1:])
		if err != nil || n <= 1 {
			continue
		}
		switch l[0] {
		case '+':
			groups[n] = true
		case '-':
			delete(groups, n)
		}
	}
	guardKill(groups)
	return 0
}
