# D03 + D47: while the session card is on screen the page hears only the card's keys and the browser's plain ones; the tools say why they
# do not open (session elsewhere · folder away · no server) and closing always works; "take it back" after a server restart is never silent.
import os, sys, subprocess, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

H = os.path.join(TMP, 'home'); os.makedirs(H)
A, B = os.path.join(H, 'projA'), os.path.join(H, 'projB')
for d, f in ((A, 'app.ts'), (B, 'b.ts')):
    os.makedirs(d); open(os.path.join(d, f), 'w').write('const a = 1;\n')

def other_tab(br, url, path):   # a second tab takes the free session, moves the server and goes away
    pb = page(br, url); ready(pb)
    pb.evaluate("p => call('chroot', {path: p}).catch(() => {})", path); pb.close(); time.sleep(.8)
COUNT = "(() => { if (window.__n === undefined) { window.__n = 0; const c = window.call; window.call = function (...a) { __n++; return c.apply(this, a); }; } return __n; })()"   # calls of call(), sent or not
PANELS = "['pal', 'oc', 'peek', 'df', 'term', 'cm', 'gitView'].filter(id => !$(id).hidden).join(',')"
KEYS = ['Meta+p', 'Meta+b', 'Meta+g', 'Alt+o', 'Alt+t', 'Alt+k', 'Alt+g', 'Meta+s', 'Alt+l', 'Meta+f', 'Meta+Shift+f', 'F12', 'Alt+w', 'x', 'Backspace']
PREVENTED = "c => !document.getElementById('ta').dispatchEvent(new KeyboardEvent('keydown', {code: c, key: c.slice(3).toLowerCase(), metaKey: true, bubbles: true, cancelable: true}))"
def blocked(pg):   # every editor key under the card: no panel opens, nothing sent, text and font as they were
    n0, t0, f0, p0 = ev(pg, COUNT), text(pg), ev(pg, 'fi'), ev(pg, PANELS)   # p0: the terminal of the last visit may be open since the load
    for k in KEYS: key(pg, k, .08)
    time.sleep(.3); return ev(pg, PANELS) == p0 and ev(pg, COUNT) == n0 and text(pg) == t0 and ev(pg, 'fi') == f0 and ev(pg, "!$('ses').hidden")
def says(pg, what): return what in state(pg)['tag']

binary = build()
with browser() as br:
    srv = start(binary, A, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts')

    # away: typing works, Live that was on switches off, Alt+O opens the folder picker
    type_text(pg, 'const a = 2;\n'); key(pg, 'Alt+l'); live_on = ev(pg, 'cur.lv && cur.lv.on')
    cut_socket(pg); other_tab(br, srv.url, '~/projB'); os.rename(A, A + '_x'); restore_socket(pg); waits(pg, 'away', 'away')
    type_text(pg, 'const a = 3;\n'); key(pg, 'Alt+l')
    check('away: typing works and Live switches off', live_on and ev(pg, 'away') and text(pg) == 'const a = 3;\n' and ev(pg, '!cur.lv.on'), str(state(pg)['tag']))
    key(pg, 'Alt+o'); check('away: Alt+O opens the folder picker', ev(pg, "!$('pal').hidden && palMode === 'dirs'"))
    key(pg, 'Escape'); os.rename(A + '_x', A); cut_socket(pg); restore_socket(pg); waits(pg, "!away", 'back')

    # offline: the tools say so once each, an open panel still closes
    key(pg, 'Alt+t'); wait(pg, "!$('term').hidden", 'terminal'); cut_socket(pg); key(pg, 'Alt+t')
    check('offline: an open terminal closes', ev(pg, "$('term').hidden"))
    res = []
    for k, panel in (('Alt+t', 'term'), ('Alt+k', 'cm'), ('Alt+l', None)):
        pg.focus('#ta'); key(pg, k, .25); res.append(says(pg, 'нет связи с сервером') and (panel is None or ev(pg, f"$('{panel}').hidden")))
        ev(pg, "flashMsg = null, paintTag()")
    check('offline: terminal, commit, Live say «нет связи с сервером»', all(res), str(res))
    restore_socket(pg); pg.focus('#ta')

    # the question: a second page while A holds the session
    pb = page(br, srv.url); wait(pb, lambda s: s['ses'] == 'ask', 'the question')
    check('question: editor keys are swallowed', blocked(pb), ev(pb, PANELS))
    key(pb, 'Escape'); esc_ok = state(pb)['ses'] == 'idle' and ev(pb, "document.activeElement !== $('sesGo')"); key(pb, 'Enter'); time.sleep(.6)
    check('question: Esc takes the focus off the button, Enter after it takes nothing', esc_ok and state(pb)['ses'] == 'idle' and state(pg)['ses'] == '')

    # taken away: A shows the card and hears only the card's keys
    pb.click('#sesGo'); wait(pg, lambda s: s['ses'] == 'out', 'A loses the session'); pg.bring_to_front(); pg.focus('#ta')
    check('taken: editor keys are swallowed, text unchanged', blocked(pg), ev(pg, PANELS))
    pg.focus('#ta'); t0, n0 = text(pg), ev(pg, COUNT)
    for k in ('Tab', 'Enter', 'Backspace', 'a', 'Shift+9', 'BracketLeft'): key(pg, k, .08)
    ev(pg, "$('term').hidden = false, tm.busy = true"); pg.focus('#tmIn'); key(pg, 'Control+c'); ev(pg, "tm.busy = false, $('term').hidden = true")
    check('taken: keys in the text and in the terminal field change and send nothing; the text is read-only', text(pg) == t0 and ev(pg, COUNT) == n0 and ev(pg, 'ta.readOnly'))
    check('taken: Cmd+C and Cmd+A stay the browser\'s, Cmd+P does not', not pg.evaluate(PREVENTED, 'KeyC') and not pg.evaluate(PREVENTED, 'KeyA') and pg.evaluate(PREVENTED, 'KeyP'))
    ev(pg, "termToggle(true), palette('dirs'), cmOpen(), gitToggle(true)"); time.sleep(.3)
    check('taken: tools say «сессия в другой вкладке», never «нет связи с сервером»', says(pg, 'сессия в другой вкладке') and ev(pg, PANELS) == '' and 'нет связи с сервером' not in ev(pg, 'document.body.innerText'))
    pg.click('#sesGo'); wait(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'A takes it back', 10); time.sleep(.5); pg.focus('#ta'); key(pg, 'Meta+p')
    check('taken back: the tab works, hotkeys work, the text is editable', ev(pg, "!$('pal').hidden && !ta.readOnly") and state(pb)['ses'] == 'out'); key(pg, 'Escape')

    # restart: "take it back" after the server started again on the same port says so
    pb.click('#sesGo'); wait(pg, lambda s: s['ses'] == 'out', 'A loses it again'); pb.close()
    port = re.search(r':(\d+)/', srv.url).group(1); stop(srv); time.sleep(.4)
    log = os.path.join(TMP, 'again.log'); p2 = subprocess.Popen([binary, '-no-open', '-port', port, A], cwd=TMP, stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, HOME=H))
    try:
        time.sleep(1.2); pg.click('#sesGo')
        check('restart: «вернуть сессию сюда» says the server was restarted', waits(pg, "$('sesD').textContent.includes('перезапущен')", 'the restart message'), ev(pg, "$('sesD').textContent"))
        # the question after a restart: Enter does not spin on reconnecting, it says so
        url2 = re.search(r'open:\s+(http\S+)', open(log).read()).group(1)
        pc = page(br, url2); wait(pc, 'pf.loaded', 'the settings of the machine'); ready(pc); pd = page(br, url2); wait(pd, lambda s: s['ses'] == 'ask', 'the question on the new server')
        p2.terminate(); p2.wait(3); time.sleep(.4)
        p2 = subprocess.Popen([binary, '-no-open', '-port', port, A], cwd=TMP, stdout=open(log + '3', 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, HOME=H)); time.sleep(1.2)
        pd.bring_to_front(); key(pd, 'Enter')
        check('question after a restart: Enter says the server was restarted', waits(pd, "$('sesD').textContent.includes('перезапущен')", 'the restart message'), ev(pd, "$('sesD').textContent"))
    finally:
        p2.terminate(); p2.wait(3)
    errs = [e for e in pg.errs if 'WebSocket connection' not in e]   # the refused socket of the restart part is expected
    check('no page errors', not errs, str(errs[:2]))
done('session keys')
