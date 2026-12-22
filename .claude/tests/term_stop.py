# "The terminal cannot be stopped": a running command of the terminal strip stops in every real case.
#   page: Ctrl+C with the focus in the line, after a click on the output, with output text selected, in the code,
#         after Esc; Cmd+C; after a reload, a cut socket, the panel closed and opened again
#   server: children in the background, a pipe, a wrapper script, SIGINT ignored: nothing is left, the run ends
# The page goes through the line of zsh itself and through the shell of step 1 (BEACON_TERM=shell); set, BEACON_TERM leaves one. The server
# part is of the shell of step 1 ("termkill"): Ctrl+C with the line of zsh is a key, its cases are in termzle_test.go.
#   python3 .claude/tests/term_stop.py [binary]
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import WS, tree, alive, reap, sleeps, live, foreground, ways

BUSY = "document.getElementById('term').classList.contains('busy')"

def run_cmd(pg, cmd):
    term_run(pg, cmd, end=False)
    return waits(pg, BUSY, 'busy', 3) and wait_sleep(cmd)
def wait_sleep(cmd):
    n = cmd.split('sleep ')[1].split()[0].strip(";'\"")
    t = time.time() + 4
    while time.time() < t:
        if sleeps(n): return True
        time.sleep(.1)
    return False
def stopped(pg, n, what, t=4):
    what = os.environ.get('BEACON_TERM', '') + ' ' + what
    ok = waits(pg, '!' + BUSY, what + ': the prompt back', t); end = time.time() + t
    while sleeps(n) and time.time() < end: time.sleep(.1)
    left = sleeps(n); reap(left)
    check(what + ': stops (prompt back, no sleep left)', ok and not left, (ok, left))

def page_cases(binary, way):
    print('      -- BEACON_TERM=' + way); check_ = lambda name, *a: check((way or 'default') + ' ' + name, *a)
    s = start(binary, project({'app.ts': 'const a = 1\n'}))
    with browser() as br:
        pg = page(br, s.url); ready(pg); open_file(pg, 'app.ts')
        if ev(pg, "document.getElementById('term').hidden"): key(pg, 'Alt+t', .4)
        # 1 the focus
        run_cmd(pg, 'sleep 201'); key(pg, 'Control+c'); stopped(pg, 201, '1a Ctrl+C in the line')
        run_cmd(pg, 'echo out-line; sleep 202'); time.sleep(.3)
        box = pg.locator('#tmLog .tl').first.bounding_box(); pg.mouse.click(box['x'] + 5, box['y'] + box['height'] / 2); time.sleep(.2)
        print('      after a click on the output, focus:', ev(pg, 'document.activeElement.id'))
        key(pg, 'Control+c'); stopped(pg, 202, '1b Ctrl+C after a click on the output')
        run_cmd(pg, 'echo select-me-please; sleep 203'); time.sleep(.3)
        b = pg.locator('#tmLog .tl').last.bounding_box(); pg.mouse.move(b['x'] + 2, b['y'] + b['height'] / 2); pg.mouse.down(); pg.mouse.move(b['x'] + 60, b['y'] + b['height'] / 2); pg.mouse.up(); time.sleep(.2)
        print('      with output selected, focus:', ev(pg, 'document.activeElement.id'), 'selection:', repr(ev(pg, 'String(getSelection())')))
        key(pg, 'Control+c'); stopped(pg, 203, '1c Ctrl+C with output text selected')
        run_cmd(pg, 'sleep 204'); pg.focus('#ta'); time.sleep(.1); key(pg, 'Control+c'); stopped(pg, 204, '1d Ctrl+C with the focus in the code')
        run_cmd(pg, 'sleep 205'); key(pg, 'Escape'); print('      after Esc, focus:', ev(pg, 'document.activeElement.id')); key(pg, 'Control+c'); stopped(pg, 205, '1e Ctrl+C after Esc')
        # 2 the keys
        run_cmd(pg, 'sleep 206'); key(pg, 'Meta+c'); time.sleep(1); check_('2a Cmd+C copies, it does not stop (no new key)', ev(pg, BUSY) and sleeps(206)); key(pg, 'Control+c'); stopped(pg, 206, '2a then Ctrl+C')
        run_cmd(pg, 'sleep 215'); pg.evaluate('termToggle(false)'); time.sleep(.3)
        print('      panel closed from the code: hidden', ev(pg, "document.getElementById('term').hidden"))
        if ev(pg, "document.getElementById('term').hidden"): pg.focus('#ta'); key(pg, 'Control+c'); time.sleep(1); check_('4d Ctrl+C in the code with the panel closed does not stop the hidden command', ev(pg, BUSY) and sleeps(215)); pg.evaluate('termToggle(true)'); time.sleep(.3)
        key(pg, 'Control+c'); stopped(pg, 215, '4d then Ctrl+C with the panel open')
        # 4 the page
        run_cmd(pg, 'sleep 207'); key(pg, 'Alt+t', .3); key(pg, 'Alt+t', .3)
        print('      panel closed and opened: hidden', ev(pg, "document.getElementById('term').hidden"), 'focus', ev(pg, 'document.activeElement.id'), 'busy', ev(pg, BUSY))
        key(pg, 'Control+c'); stopped(pg, 207, '4a Ctrl+C after the panel was closed and opened')
        run_cmd(pg, 'sleep 208'); cut_socket(pg); restore_socket(pg); stopped(pg, 208, '4b a cut socket')
        run_cmd(pg, 'sleep 209'); pg.reload(); ready(pg); stopped(pg, 209, '4c a reload', 6)
        check_('page: no errors', not pg.errs, pg.errs)
    stop(s)

def server_cases(binary):
    s = start(binary, project({'w.sh': 'sleep 214\n'})); w = WS(s.url); root = w.call('hello', sid='TSTOP')['dir']
    if live(): w.term(root, 'echo ready', 20)                                 # the rc files are read: the stops below are of commands, not of a start
    for name, cmd, n in [('3a children in the background', "sh -c 'sleep 210 & sleep 210; wait'", 210), ('3b a pipe', 'sleep 211 | cat', 211),
                         ('3c SIGINT ignored', "trap '' INT; sleep 212", 212), ('3d a wrapper script', 'sh w.sh', 214),
                         ('3e a child that leaves the group', "python3 -c 'import os,time; os.setpgid(0,0); time.sleep(213)'", 213)]:
        r = w.call('term', text=cmd, root=root); time.sleep(1.2); kids = [k for k in foreground(tree(s.p.pid)) if 'guard' not in alive([k]).get(k, '')]
        t0 = time.time(); w.call('termkill')
        try: e = w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'end' and e.get('run') == r['run'], 6); dt = time.time() - t0
        except AssertionError: e, dt = {}, None
        time.sleep(.3); left = alive(kids); print(f'      {name}: end in {dt and round(dt, 2)} s, left {left}')
        if n in (210, 213): check(name + ': the run ends within 2 s (what left on purpose, as in a real terminal, may stay)', e.get('killed') and not e.get('gone') and dt is not None and dt < 2.2, (dt, e.get('killed'), e.get('gone'), e.get('why'), e))
        else: check(name + ': the run ends within 2 s, nothing left', e.get('killed') and not e.get('gone') and dt is not None and dt < 2 and not left, (e, dt, left))
        reap(list(left)); reap(sleeps(n))
    if live(): live_cases(w, root); return stop(s)
    out, end = w.term(root, 'cat; read x; echo got')
    check('3f cat and read get no input: they end at once', end.get('code') == 0 and 'got' in out, (out, end))
    stop(s)

def live_cases(w, root):                                                      # without BEACON_TERM=line
    isend = lambda e: e.get('ev') == 'term' and e.get('k') == 'end'
    w.term(root, 'trap - INT; export KEEP=1'); r = w.call('term', text='cat; read x; echo got=$x', root=root); time.sleep(.5)
    a = [w.call('terminput', run=r['run'], root=root, **k) for k in (dict(text='to cat'), dict(eof=True))]; time.sleep(.3)
    a.append(w.call('terminput', run=r['run'], root=root, text='to read')); e = w.until(isend, 5); out = ''.join(o['s'] for o in w.evs if o.get('k') == 'out' and o.get('run') == r['run'])
    check('3f cat gets a line and the end of input, read gets the next line', all(x.get('ok') for x in a) and e.get('code') == 0 and 'got=to read' in out, (a, out, e))
    for name, cmd in (('3g SIGINT ignored below the shell', "(trap '' INT; sleep 216)"), ('3h a loop of the shell itself', 'while :; do :; done')):
        w.call('term', text=cmd, root=root); time.sleep(.6); t0 = time.time(); w.call('termkill')
        e = w.until(isend, 6); check(name + ': ends', e.get('killed') and not e.get('gone') and time.time() - t0 < 2.2, e); reap(sleeps(216))
    out, end = w.term(root, 'echo keep=$KEEP'); check('3i export is alive after Ctrl+C', out == 'keep=1\n', out)

if __name__ == '__main__':
    binary = sys.argv[1] if len(sys.argv) > 1 else build()
    for way in ways(): page_cases(binary, way)
    os.environ.setdefault('BEACON_TERM', 'shell'); server_cases(binary)
    done('term_stop')
