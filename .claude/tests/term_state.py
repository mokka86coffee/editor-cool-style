# The state of the terminal on the page (tmSet in web/js/tools/terminal.js) as a table: which terminal it is (ask, line, shell, zle) and what is with
# the shell of zsh's own line (none, opening, live, dead), after each thing that can happen: the first answer, a refusal, the death of the shell, a cut
# connection, another folder, a command entered before the answer. In every mode of the server.
#   python3 .claude/tests/term_state.py
from beacon_test import *
from term_zle import SENT, STILL

# the pair told by what the rest of the page asks (tm.zle, tm.dead, the events held for an answer, the live view), and the two fields themselves
PAIR = """[tm.zle === undefined ? 'ask' : tm.zle ? 'zle' : tm.v ? 'shell' : 'line', tm.zle ? tm.dead ? tm.hold ? 'opening' : 'dead' : 'live' : tm.hold ? 'opening' : 'none']"""
FIELDS = '[tm.kind || null, tm.sh || null]'
OLD = os.environ.get('OLD')                                                   # OLD=1: a page from before the fields
def is_(pg, name, want, t=8):
    ok = waits(pg, "JSON.stringify(%s) === '%s'" % (PAIR, str(want).replace("'", '"').replace(' ', '')), name, t)
    got = ev(pg, '[%s, %s]' % (PAIR, FIELDS)); check(name + ': ' + ' '.join(want), ok and (OLD or got[1] == want), got)
def now(pg, name, js, want):                                                  # the pair in the same task as js, before any answer
    got = ev(pg, '(() => { %s; return [%s, %s]; })()' % (js, PAIR, FIELDS)); check(name + ': ' + ' '.join(want), got[0] == want and (OLD or got[1] == want), got)
def log(pg): return pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); return document.getElementById('tmLog').textContent; }")
def fake(pg, js): ev(pg, '__fake = %s, 0' % js)
# NO: only termopen is answered so, the server itself is the one with a live shell: the line of the page over it
NO, REFUSE = "o => o.op === 'termopen' ? { ok: true, live: false } : 0", "o => o.op === 'termopen' ? { ok: false, err: 'x' } : 0"
def opened(pg):
    ready(pg)
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)

def zle(br, binary):
    os.environ['BEACON_TERM'] = 'zle'; s = start(binary, project(), cwd=REPO)
    pg = page(br, s.url, STILL + SENT + 'window.__slow = 1500;'); opened(pg); is_(pg, 'the first question', ['ask', 'opening'], 3)
    pg.focus('#tmIn'); pg.keyboard.type('echo early'); key(pg, 'Enter'); is_(pg, 'the answer, a command waited for it', ['zle', 'live'], 15)
    check('the command ran in zsh', waits(pg, "tmLog.textContent.includes('early') && !tm.busy".replace('tmLog', "$('tmLog')"), 'early')); ev(pg, '__slow = 0'); term_ready(pg)
    now(pg, 'another folder: the shell lives on while asked', 'tmOpen(true)', ['zle', 'live']); is_(pg, 'and after the answer', ['zle', 'live']); wait(pg, '!tm.hold', 'the answer')
    now(pg, 'killed', "onTerm({ ev: 'term', k: 'gone', code: 0, why: 'signal' })", ['zle', 'dead'])
    fake(pg, REFUSE); now(pg, 'Enter: a new one is on its way', 'tmOpen(true)', ['zle', 'opening']); is_(pg, 'it did not start', ['zle', 'dead']); check('and it is said', 'оболочка не запустилась' in log(pg), log(pg))
    fake(pg, "o => o.op === 'termopen' ? { ok: true, live: true, fresh: true, cwd: tm.cwd } : o.op === 'termkeys' ? { ok: true } : 0")
    now(pg, 'Enter again, typed on meanwhile', "__k.length = 0; tmOpen(true); tmKeys('ab'); tmKeys('c')", ['zle', 'opening']); is_(pg, 'it is there', ['zle', 'live']); check('what was typed went to it in order', waits(pg, "__k.join('') === 'abc'", 'keys', 3), ev(pg, '__k'))
    fake(pg, 'null'); cut_socket(pg); is_(pg, 'the connection is cut', ['zle', 'dead']); restore_socket(pg); ready(pg); is_(pg, 'and back', ['zle', 'live'])
    now(pg, 'cut with a question on its way', "tmDead(); tmOpen(true); tmHalt('связь оборвалась')", ['zle', 'dead'])
    cut_socket(pg); fake(pg, NO); restore_socket(pg); ready(pg); is_(pg, 'a server without it', ['shell', 'none']); check('the line of the page is back', ev(pg, "document.getElementById('tmIn').tagName === 'INPUT' && !$('term').classList.contains('zle')"))
    cut_socket(pg); is_(pg, 'the line, cut', ['shell', 'none']); fake(pg, 'null'); restore_socket(pg); ready(pg); is_(pg, 'zsh again', ['zle', 'live'])
    check('no errors', pg.errs == [], pg.errs)
    # the question itself fails
    pg = page(br, s.url, STILL + SENT + 'window.__fake = %s;' % REFUSE); time.sleep(.5); waits(pg, "!$('ses').hidden", 'the card'); pg.click('#sesGo'); opened(pg); is_(pg, 'the first question failed', ['ask', 'none'])
    fake(pg, "o => o.op === 'termopen' ? { ok: true, live: false } : o.op === 'term' ? { ok: false, err: 'bad command' } : 0")
    ev(pg, "tmRun('foo'), setTimeout(() => tmOpen(true), 10), 0"); is_(pg, 'the answer is no', ['shell', 'none']); check('a command refused before it: said, the line is free', waits(pg, "!tm.busy && $('tmLog').textContent.includes('команда не принята')", 'the note', 3), log(pg))
    check('no errors', pg.errs == [], pg.errs); stop(s)

def plain(br, binary, mode):
    os.environ['BEACON_TERM'] = mode; s = start(binary, project(), cwd=REPO); pg = page(br, s.url, STILL + SENT); opened(pg); term_ready(pg)
    is_(pg, mode + ': the first answer', [mode, 'none']); term_run(pg, 'echo one'); is_(pg, mode + ': a command', [mode, 'none']); check(mode + ': its output', 'one' in log(pg).replace('echo one', ''), log(pg))
    ev(pg, "tmSay('ошибка', 'err')"); l = log(pg); check(mode + ': a line of the page', 'ошибка' in l, l)
    pg.focus('#tmIn'); pg.keyboard.type('half'); key(pg, 'Control+c'); l = log(pg); check(mode + ': Ctrl+C at the prompt', '❯ half^C' in l and ev(pg, 'tmIn.value') == '', l)
    term_run(pg, 'sleep 30', end=False); cut_socket(pg); is_(pg, mode + ': cut', [mode, 'none']); check(mode + ': said, the line is free', 'команда остановлена' in log(pg) and not ev(pg, 'tm.busy'))
    restore_socket(pg); ready(pg); term_ready(pg); is_(pg, mode + ': back', [mode, 'none']); term_run(pg, 'echo two'); check(mode + ': works', 'two' in log(pg).replace('echo two', ''))
    pg.focus('#tmIn'); key(pg, 'Control+l'); check(mode + ': wiped', log(pg).strip() == '', log(pg)); check('no errors', pg.errs == [], pg.errs); stop(s)

if __name__ == '__main__':
    b = build()
    with browser() as br:
        zle(br, b)
        for m in ('shell', 'line'): plain(br, b, m)
    done('term_state')
