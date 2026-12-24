# The listeners of the terminal on window and document (Р46): there while the panel is open, none when it is closed, whichever terminal it is; what the mouse had
# begun when the panel closed is ended by the closing; the size before the first screen is measured without a screen.
#   python3 .claude/tests/term_listeners.py
import json
from beacon_test import *
from term_zle import STILL, SENT

SHUT = "try { localStorage.setItem('beacon-term', '0'); } catch (e) {}"           # the panel was closed at the last visit
class Ears:
    def __init__(self, pg):
        self.cdp = pg.context.new_cdp_session(pg); self.src = {}
        self.cdp.on('Debugger.scriptParsed', lambda o: self.src.__setitem__(o['scriptId'], o['url'])); self.cdp.send('Debugger.enable')
    def all(self):
        out = []
        for t in ('window', 'document'):
            o = self.cdp.send('Runtime.evaluate', {'expression': t})['result']['objectId']
            for l in self.cdp.send('DOMDebugger.getEventListeners', {'objectId': o})['listeners']:
                f = self.src.get(l['scriptId'], '').split('?')[0].split('/')[-1]
                if f in ('terminal.js', 'term-view.js', 'term-keys.js'): out.append(f + ':' + l['type'])
        return sorted(out)
def toggle(pg, on):
    ev(pg, 'termToggle(%s), 0' % json.dumps(on)); time.sleep(.3)
def count(pg, ears, name):
    a = ears.all(); toggle(pg, False); b = ears.all(); check(name + ': closed, none', b == [], b)
    toggle(pg, True); c = ears.all(); check(name + ': open again, the same %d' % len(a), len(a) > 9 and c == a, [a, c])
    toggle(pg, True); check(name + ': opened twice, not doubled', ears.all() == a)

def zle(br, b):
    os.environ['BEACON_TERM'] = 'zle'; s = start(b, project(), cwd=REPO); pg = page(br, s.url, STILL + SENT + SHUT); ready(pg); open_file(pg, 'app.ts'); ears = Ears(pg)
    check('never opened: none', ears.all() == [], ears.all())
    ev(pg, "(window.__views = 0, termView = (f => (...a) => { __views++; return f(...a); })(termView), 0)")
    toggle(pg, True); term_ready(pg); check('one screen made on opening, none to measure', ev(pg, '__views') == 1, ev(pg, '__views'))
    term_run(pg, 'echo $COLUMNS-$LINES'); g = ev(pg, 'tm.v.size()'); check('zsh has begun with the size of the panel', waits(pg, "$('tmLog').textContent.includes('%d-%d')" % (g['cols'], g['rows']), 'size', 3), g)
    count(pg, ears, 'zle')
    # a selection begun and left by the closing: drawing goes on afterwards
    pg.evaluate("document.querySelector('#tmLog .tl').dispatchEvent(new MouseEvent('mousedown', { button: 0, buttons: 1, bubbles: true, cancelable: true }))")
    toggle(pg, False); ev(pg, "dispatchEvent(new MouseEvent('mouseup')), 0"); toggle(pg, True); term_run(pg, 'echo af""ter')
    check('closed with the button down: drawing goes on', waits(pg, "[...document.querySelectorAll('#tmLog .tl')].some(e => e.textContent.trimEnd() === 'after')", 'after', 4))
    # selected in the terminal, the selection gone while it was closed
    ev(pg, "document.activeElement.blur(), getSelection().selectAllChildren(document.querySelector('#tmLog .tl')), 0"); time.sleep(.1); check('selected', ev(pg, 'tm.v.picked()'))
    toggle(pg, False); ev(pg, 'getSelection().removeAllRanges(), 0'); time.sleep(.1); toggle(pg, True); check('the selection dropped while closed is known on opening', ev(pg, '!tm.v.picked()'))
    # a program with the mouse, the button down when the panel closes: it is told of the release, once
    term_run(pg, "stty -echo; printf '\\e[?1002h\\e[?1006hprog'; cat >/dev/null", end=False); wait(pg, 'tm.m.mouse > 0', 'the mouse'); time.sleep(.3)
    r = pg.evaluate("(e => { const r = e.getBoundingClientRect(); return [r.left + 5, r.top + r.height / 2]; })([...document.querySelectorAll('#tmLog .v-on')].filter(e => e.textContent.trim()).pop())")
    ev(pg, '__k.length = 0'); pg.mouse.move(*r); pg.mouse.down(); time.sleep(.1); toggle(pg, False); pg.mouse.up(); time.sleep(.1); toggle(pg, True)
    k = ev(pg, "__k.join('')"); up = [x for x in k.split('\x1b[<') if x.endswith('m')]; down = [x for x in k.split('\x1b[<') if x.endswith('M')]
    check('the release is told once, in the cell of the press', len(up) == 1 and down and up[0][:-1] == down[0][:-1], k)
    pg.focus('#tmIn'); key(pg, 'Control+c', .3); check('no errors', pg.errs == [], pg.errs); stop(s)

def plain(br, b, mode):
    os.environ['BEACON_TERM'] = mode; s = start(b, project(), cwd=REPO); pg = page(br, s.url, STILL + SENT); ready(pg); toggle(pg, True); term_ready(pg); ears = Ears(pg)
    a = ears.all(); toggle(pg, False); c = ears.all(); check(mode + ': closed, none', c == [], c); toggle(pg, True); check(mode + ': open again, the same', a and ears.all() == a, a)
    term_run(pg, 'echo one'); check(mode + ': works', waits(pg, "$('tmLog').textContent.replace('echo one', '').includes('one')", 'one', 4))
    pg.focus('#tmIn'); pg.keyboard.type('abc'); key(pg, 'ArrowLeft'); check(mode + ': the caret of the line follows', ev(pg, "$('tmCur').textContent") == 'c'); check('no errors', pg.errs == [], pg.errs); stop(s)

if __name__ == '__main__':
    b = build()
    with browser() as br:
        zle(br, b)
        for m in ('shell', 'line'): plain(br, b, m)
    done('term_listeners')
