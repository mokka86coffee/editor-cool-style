# «Плита» at rest (D513, js/editor/slab.js, slab-draw.js): Alt+E opens it over the page and closes it, Esc closes it. As many cards as slabSplit has parts; the
# keys never reach the code under it; what stands still is drawn once for a file and a size of the window; a frame is only its own dust. What it covers has no
# frame and no running animation. Closed: no canvas, frame, timer or listener of it. A window over it keeps its own Esc; the light theme has the same dark view.
#   python3 .claude/tests/slab.py
from beacon_test import *

FIX = os.path.join(REPO, '.claude', 'tests', 'fixtures', 'slab')
FILES = {n: open(os.path.join(FIX, n), encoding='utf-8').read() for n in ('NotePanel.tsx', 'TaskQueue.ts')}
CLASS = 'export class Big {\n' + ''.join(f'  step{i}(x: number) {{\n' + ''.join(f'    const v{k} = x * {k} + this.step{(i + 1) % 60}(x);\n' for k in range(9)) + '  }\n\n' for i in range(60)) + '}\n'
FILES |= {'big.ts': CLASS, 'main.go': 'package main\n\nimport "fmt"\n\nfunc one() {\n\tfmt.Println(1)\n}\n\nfunc two() {\n\tone()\n}\n', 'notes.txt': 'one\ntwo\n', 'empty.ts': ''}
# every requestAnimationFrame, by the name of what asked for it; every listener put on window or document and taken off, by the kind
SPY = """(() => { window.__raf = {}; const r = window.requestAnimationFrame; window.requestAnimationFrame = f => { const n = f.name || '?'; __raf[n] = (__raf[n] || 0) + 1; return r.call(window, f); };
  window.__on = {}; for (const [k, d] of [['addEventListener', 1], ['removeEventListener', -1]]) { const f = EventTarget.prototype[k]; EventTarget.prototype[k] = function (t, ...a) { if (!this || this === window || this === document) __on[t] = (__on[t] || 0) + d; return f.call(this, t, ...a); }; } })()"""
ON = "slabOn && !$('sb').hidden && document.querySelectorAll('#sb .sb-card').length > 0"
OFF = "!slabOn && $('sb').hidden && !$('sb').childNodes.length && !document.documentElement.classList.contains('sb-open') && slab.me.raf === 0 && slab.me.rz === 0"
def frames(pg, s=1): return ev(pg, f"(async () => {{ window.__raf = {{}}; await new Promise(r => setTimeout(r, {s * 1000})); return __raf; }})()")
def opened(pg): pg.keyboard.press('Alt+e'); return waits(pg, ON, 'the slab')
def closed(pg, k='Escape'): pg.keyboard.press(k); return waits(pg, OFF, 'the end of the slab', 3)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, SPY); ready(pg); open_file(pg, 'NotePanel.tsx'); pg.focus('#ta'); t0 = text(pg); on0 = ev(pg, "({...__on})")
    if not ev(pg, "typeof slab === 'object'"): check('Alt+E opens the slab', False, 'there is no slab.js'); done('slab')
    check('closed from the start: no canvas, no frame', ev(pg, OFF) and 'slabFrame' not in frames(pg))
    check('Alt+E opens it', opened(pg))
    check('a card for every part of slabSplit, two names over the columns', ev(pg, "(() => { const w = slabSplit(ta.value, 'NotePanel.tsx'); return document.querySelectorAll('#sb .sb-card').length === w[0].parts.length + w[1].parts.length && document.querySelectorAll('#sb .sb-wing').length === 2; })()"))
    check('the focus has left the code', ev(pg, "document.activeElement.id") == 'sb')
    pg.keyboard.type('abc x'); pg.keyboard.press('Enter'); pg.keyboard.press('Backspace'); pg.keyboard.press('Meta+d'); pg.keyboard.press('Alt+a'); time.sleep(.2)
    check('what is typed does not change the file, Alt+A takes no line that is not seen', text(pg) == t0 and not ev(pg, "cur.dirty") and ev(pg, "!document.querySelector('.pk-card')"))
    waits(pg, "slabDraw.st.dusts > 3", 'its frames', 10); f = frames(pg, 2); b = ev(pg, "slabDraw.st.bases")
    check('open: no frame but its own, and they do come', set(f) == {'slabFrame'} and f['slabFrame'] > 2, [f, ev(pg, '[slabOn, vis, gitOpen, still, document.hidden, slab.me.raf, running]')])
    check('open: what stands still was drawn once', b == 1, b)
    run = ev(pg, "document.getAnimations().filter(a => a.animationName && a.playState === 'running' && a.effect.target && !a.effect.target.closest('#sb')).map(a => a.animationName + ' ' + (a.effect.target.id || a.effect.target.className))")
    check('no animation goes on under it', not run, run)
    check('nothing under it is painted: the code, the menu, the scene', ev(pg, "[ta, $('side'), $('gl'), $('ring'), $('strip')].every(e => getComputedStyle(e).visibility === 'hidden')"))
    pg.set_viewport_size({'width': 1300, 'height': 820}); time.sleep(.8)
    check('another size of the window: drawn once more, for that size', ev(pg, "slabDraw.st.bases") == b + 1 and ev(pg, "document.querySelector('#sb .sb-all').width") == 1300, ev(pg, "slabDraw.st.bases"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.8); cards = ev(pg, "[...document.querySelectorAll('#sb .sb-card')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    check('every card is in the window', all(l >= 0 and t >= 0 and r <= 1440 and bt <= 900 for l, t, r, bt in cards), cards[:3])
    # the windows over it
    pg.keyboard.press('Meta+p'); time.sleep(.3); check('the palette opens over it', ev(pg, "!$('pal').hidden && slabOn")); pg.keyboard.press('Escape'); time.sleep(.3)
    check('Esc closes the palette, not the slab', ev(pg, "$('pal').hidden && slabOn"))
    pg.keyboard.press('Alt+g'); time.sleep(.5); g = frames(pg, .6); check('git over it: its frames stop', ev(pg, "gitOpen") and 'slabFrame' not in g, g); ev(pg, "gitToggle(false)"); time.sleep(.3)
    check('git closed: they go on', ev(pg, "slabOn") and frames(pg, .5).get('slabFrame', 0) > 2)
    cv = ev(pg, "(window.__cv = [...document.querySelectorAll('#sb canvas')]).reduce((n, c) => n + c.width * c.height, 0)")
    check('Esc closes it', closed(pg)); check('no pixel of its canvases is kept', cv > 0 and ev(pg, "__cv.reduce((n, c) => n + c.width * c.height, 0)") == 0, cv)
    check('the focus is in the code, the text as it was', ev(pg, "document.activeElement === ta") and text(pg) == t0)
    f = frames(pg); check('closed: no frame of it in a second, the scene goes on', 'slabFrame' not in f and f.get('frame', 0) > 0, f)
    on1 = ev(pg, "({...__on})"); left = {k: v - on0.get(k, 0) for k, v in on1.items() if k in ('resize', 'visibilitychange', 'mousemove', 'wheel', 'keydown', 'scroll') and v != on0.get(k, 0)}
    check('closed: no listener of it is left', not left, left)
    check('Alt+E closes it too, and nothing is typed', opened(pg) and closed(pg, 'Alt+e') and text(pg) == t0)
    n = ev(pg, "slabDraw.st.dusts"); pg.keyboard.type('q'); time.sleep(.2); check('after it the keys type again, no dust is drawn', text(pg) != t0 and ev(pg, "slabDraw.st.dusts") == n); ev(pg, "histStep(-1)")
    # the tree, the terminal, the search over the code, a jump
    tree_open(pg); opened(pg);   # Alt+S is the tree still
    check('the slab over the tree: it steps aside', ev(pg, "!RP.shown && RAIL.mm === 1")); closed(pg); check('... and comes back', waits(pg, TREE_ON, 'the tree', 3)); pg.keyboard.press('Alt+s')
    ev(pg, "ta.focus(); ta.setSelectionRange(...(i => [i, i + 8])(ta.value.indexOf('useNotes')))"); pg.keyboard.press('Meta+f'); time.sleep(.3); over = ev(pg, "pk.view"); pg.keyboard.press('Alt+e'); time.sleep(.3); check('open over the search in the code: the search closes', over == 'over' and ev(pg, ON + " && !pkOn()"), over)
    pg.keyboard.press('Meta+f'); time.sleep(.3); check('the search opens as a window over the slab', ev(pg, "slabOn && !$('peek').hidden && document.activeElement === $('pkIn')")); pg.keyboard.press('Escape'); time.sleep(.3); check('Esc closes the window, the next one the slab', ev(pg, "slabOn && $('peek').hidden") and closed(pg))
    opened(pg); ev(pg, "termToggle(true)"); time.sleep(.5); check('the terminal closes it: its field is seen and has the focus', ev(pg, OFF + " && document.activeElement === tmIn")); ev(pg, "termToggle(false)"); time.sleep(.2)
    opened(pg); ev(pg, "gotoLine(40)"); check('a jump to a line shows the editor', ev(pg, OFF + " && lineAt(ta.selectionStart) === 39"))
    opened(pg); ev(pg, "openFile('TaskQueue.ts')"); check('another file shows the editor', waits(pg, OFF + " && cur.path === 'TaskQueue.ts'", 'the file', 3))
    # other files
    for name, least in (('TaskQueue.ts', 5), ('big.ts', 60), ('main.go', 3), ('notes.txt', 1)):
        open_file(pg, name); ok = opened(pg); r = ev(pg, "[document.querySelectorAll('#sb .sb-card').length, slabDraw.st.threads]"); check(f'{name}: opens, no more than 600 threads', ok and r[0] >= least and 0 < r[1] <= 600, r); closed(pg)
    open_file(pg, 'empty.ts'); pg.keyboard.press('Alt+e'); time.sleep(.3); check('an empty file: the slab with no card, no error', ev(pg, "slabOn")); check('... and Esc', closed(pg))
    # a light theme
    open_file(pg, 'NotePanel.tsx'); ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'пыль'))"); wait(pg, "document.documentElement.hasAttribute('data-light')", 'the light theme'); time.sleep(.4)
    check('a light theme: the same dark view, not inverted', opened(pg) and ev(pg, "getComputedStyle($('sb')).filter") == 'none'); check('... and Esc', closed(pg))
    check('console clean', not pg.errs, pg.errs); pg.close()
    pg = page(br, srv.url, SPY + ';' + STILL); ready(pg); open_file(pg, 'NotePanel.tsx'); check('«reduce motion»: it opens and has no frame', opened(pg) and 'slabFrame' not in frames(pg, .5)); check('console clean there', not pg.errs, pg.errs); pg.close()
done('slab')
