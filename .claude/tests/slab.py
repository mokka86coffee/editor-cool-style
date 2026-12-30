# «Плита» at rest (D513, js/editor/slab.js, slab-draw.js): Alt+E opens it over the page and closes it, Esc closes it. As many cards as slabSplit has parts; the
# keys never reach the code under it; what stands still is drawn once for a file and a size of the window; a frame is only its own dust. What it covers has no
# frame and no running animation. A part opens where the mouse has come to rest, on its card or on its place on the slab, or by the arrows; its code comes up on one
# height, the old one goes out smoothly; two clicks on a line go to it in the editor, one does nothing; selected code holds the part. Alt+A puts the selected code into the pocket, with the file and the line; nothing selected — nothing. Closed: no canvas, frame, timer or listener of it. A window over it keeps its own Esc; the light theme has the same dark view.
#   python3 .claude/tests/slab.py
import json
from beacon_test import *

FIX = os.path.join(REPO, '.claude', 'tests', 'fixtures', 'slab')
FILES = {n: open(os.path.join(FIX, n), encoding='utf-8').read() for n in ('NotePanel.tsx', 'TaskQueue.ts')}
MANY = ''.join(f'export function {n}(a: number) {{\n' + '  a += 1;\n' * 17 + '  return a;\n}\n\n' for n in [f'loadNotes{i}' for i in range(29)] + ['mergeRemoteChanges', 'restoreNoteFromTrash'])
CLASS = 'export class Big {\n' + ''.join(f'  step{i}(x: number) {{\n' + ''.join(f'    const v{k} = x * {k} + this.step{(i + 1) % 60}(x);\n' for k in range(9)) + '  }\n\n' for i in range(60)) + '}\n'
FILES |= {'many.ts': MANY, 'big.ts': CLASS, 'main.go': 'package main\n\nimport "fmt"\n\nfunc one() {\n\tfmt.Println(1)\n}\n\nfunc two() {\n\tone()\n}\n', 'long.ts': 'function one(a: number) {\n  return a;\n}\n\nfunction huge(a: number) {\n' + ''.join(f'  const v{i} = one({i}); // some words to make the line long enough\n' for i in range(150)) + '}\n\nfunction two() {\n  return huge(2);\n}\n', 'wrap.ts': 'function near(a: number) {\n  return a;\n}\n\nfunction far(a: number) {\n  const all = [' + ', '.join(f'near({i})' for i in range(40)) + '];\n  return all;\n}\n', 'notes.txt': 'one\ntwo\n', 'empty.ts': ''}
# every requestAnimationFrame, by the name of what asked for it; every listener put on window or document and taken off, by the kind
SPY = """(() => { window.__raf = {}; const r = window.requestAnimationFrame; window.requestAnimationFrame = f => { const n = f.name || '?'; __raf[n] = (__raf[n] || 0) + 1; return r.call(window, f); };
  window.__on = {}; for (const [k, d] of [['addEventListener', 1], ['removeEventListener', -1]]) { const f = EventTarget.prototype[k]; EventTarget.prototype[k] = function (t, ...a) { if (!this || this === window || this === document) __on[t] = (__on[t] || 0) + d; return f.call(this, t, ...a); }; } })()"""
ON = "slabOn && !$('sb').hidden && document.querySelectorAll('#sb .sb-card').length > 0"
OFF = "!slabOn && $('sb').hidden && !$('sb').childNodes.length && !document.documentElement.classList.contains('sb-open') && slab.me.raf === 0 && slab.me.rz === 0 && !slab.me.fl && !slab.me.ink && !slab.me.tm && !slab.me.sc && !(slab.me.pans || []).length"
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
    waits(pg, "slabDraw.st.inks === 1 && slabDraw.st.dusts > 12", 'its frames', 20);   # without a video card the browser stands for up to 3 s after its first canvases, the letters of the slab among them
    f = frames(pg, 2); b = ev(pg, "slabDraw.st.bases")
    check('open: no frame but its own, and they do come', set(f) == {'slabFrame'} and f['slabFrame'] > 2, [f, ev(pg, '[slabOn, vis, gitOpen, still, document.hidden, slab.me.raf, running]')])
    check('open: what stands still was drawn once', b == 1, b)
    run = ev(pg, "document.getAnimations().filter(a => a.animationName && a.playState === 'running' && a.effect.target && !a.effect.target.closest('#sb')).map(a => a.animationName + ' ' + (a.effect.target.id || a.effect.target.className))")
    check('no animation goes on under it', not run, run)
    check('nothing under it is painted: the code, the menu, the scene', ev(pg, "[ta, $('side'), $('gl'), $('ring'), $('strip')].every(e => getComputedStyle(e).visibility === 'hidden')"))
    pg.set_viewport_size({'width': 1300, 'height': 820}); time.sleep(.8)
    check('... with its letters at once', ev(pg, "slabDraw.st.inks === slabDraw.st.bases"), ev(pg, "slabDraw.st")); check('another size of the window: drawn once more, for that size', ev(pg, "slabDraw.st.bases") == b + 1 and ev(pg, "document.querySelector('#sb .sb-all').width") == 1300, ev(pg, "slabDraw.st.bases"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.8); cards = ev(pg, "[...document.querySelectorAll('#sb .sb-card')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    y = ev(pg, "[[...document.querySelectorAll('#sb .sb-wing')].map(e => Math.round(e.getBoundingClientRect().top)), Math.min(...[...document.querySelectorAll('#sb .sb-card')].map(e => e.getBoundingClientRect().top)), innerHeight]"); check('the columns stand at the top, by the code', max(y[0]) < 230 and y[1] < 300, y)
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
    # what slept under it wakes with every way to close it: nothing is touched after, no draw() comes to help. The code is low, the window wide: the line is seen
    ev(pg, "setTheme(THEMES.findIndex(t => !document.documentElement.hasAttribute('data-light') && t[0] !== 'пыль'))"); open_file(pg, 'NotePanel.tsx'); ev(pg, "setEdH(0)"); ev(pg, "(coins = ['BTC', 'ETH', 'SOL'], paintCoins())")
    open_file(pg, 'TaskQueue.ts'); open_file(pg, 'NotePanel.tsx'); pg.focus('#ta'); time.sleep(.6)
    LIFE = """(async () => { const o = { line: 0, coin: 0, spin: 0, frame: 0 }, seen = [new MutationObserver(() => o.line++), new MutationObserver(() => o.coin++), new MutationObserver(() => { if (document.querySelector('#ringName .rn-spin')) o.spin++; })];
      seen[0].observe($('wake'), { childList: true, subtree: true, characterData: true }); seen[1].observe($('coins'), { subtree: true, attributes: true, attributeFilter: ['class'] }); seen[2].observe($('ringName'), { childList: true, subtree: true });
      wakeSt = null; wakeNextAt = performance.now() + 60000;   // no phrase: it stands still for up to 8 s
      rnSpinAt = Math.min(rnSpinAt || 1e12, performance.now() + 700); coinAt = Math.min(coinAt, Date.now() + 700); if (!slabOn) { clearTimeout(rnSpinT); rnSpinT = 0; rnSpinRun(); coinRun(); }
      window.__raf = {}; await new Promise(r => setTimeout(r, 2000)); o.frame = __raf.frame || 0; o.hidden = $('wake').hidden; seen.forEach(x => x.disconnect()); o.fx = fxFrames(); o.oc = ocLive(); o.rn = rnSeen(); return o; })()"""
    goes = lambda o: not o['hidden'] and o['line'] > 5 and o['coin'] > 0 and o['spin'] > 0 and o['frame'] > 5 and o['fx'] and o['oc'] and o['rn']
    asleep = lambda o: o['hidden'] and not (o['line'] or o['coin'] or o['spin'] or o['frame'] or o['fx'] or o['oc'] or o['rn'])
    o = ev(pg, LIFE); check('before it: the line, the coins, the spin and the scene go on', goes(o), o)
    for k in ('Escape', 'Alt+e', 'Alt+1', 'Alt+t'):
        if not ev(pg, "cur.path === 'NotePanel.tsx'"): open_file(pg, 'NotePanel.tsx')
        n = ev(pg, "order.findIndex(d => d.path === 'TaskQueue.ts') + 1"); k = f'Alt+{n}' if k == 'Alt+1' else k
        opened(pg); time.sleep(.4); s = ev(pg, LIFE); check(f'{k}: under it all of them sleep', asleep(s), s)
        pg.keyboard.press(k); ok = waits(pg, OFF, 'the end', 3); o = ev(pg, LIFE); check(f'{k} closes it: all of them go on as before', ok and goes(o), o)
        if k == 'Alt+t': ev(pg, "termToggle(false)"); time.sleep(.3)
    # its canvases are not empty: some opaque pixel round each of the points, on the slab and in the columns of cards
    open_file(pg, 'NotePanel.tsx'); opened(pg)
    INK = """(() => { const sl = document.querySelector('.sb-slab'), idle = document.querySelector('.sb-idle'), lit = (c, x, y, d, a) => { const p = c.getContext('2d').getImageData(Math.round(x) - d, Math.round(y) - d, 2 * d, 2 * d).data; let n = 0; for (let i = 3; i < p.length; i += 4) if (p[i] > a) n++; return n; };
      const k = idle.width / $('sb').clientWidth, cards = [...document.querySelectorAll('#sb .sb-card')].map(e => e.getBoundingClientRect()), mid = innerWidth / 2, edge = r => r.left + r.width / 2 < mid ? r.right : r.left;
      const L = cards.filter(r => r.left + r.width / 2 < mid), R = cards.filter(r => r.left + r.width / 2 >= mid);
      return { slab: [[.2, .2], [.7, .3], [.3, .7], [.8, .8]].map(([x, y]) => lit(sl, sl.width * x, sl.height * y, 20, 250)), threads: [L[0], L.at(-1), R[0], R.at(-1)].map(r => lit(idle, edge(r) * k, (r.top + r.height / 2) * k, 24, 20)) }; })()"""
    p = ev(pg, INK); check('the slab is drawn, the threads come to the cards of both columns', all(p['slab']) and all(p['threads']), p)
    # no key changes the hidden file or acts at its caret; the undo of the browser itself too, whose field has no focus
    closed(pg); pg.focus('#ta'); ev(pg, "(i => ta.setSelectionRange(i, i))(ta.value.indexOf('useNotes') + 2)"); pg.keyboard.type('zz'); time.sleep(.2)
    ev(pg, "window.__did = []"); ev(pg, "(() => { for (const n of ['defOpen', 'liveToggle', 'histStep']) { const f = window[n]; window['__' + n] = f; window[n] = (...a) => { __did.push(n); }; } })()")
    ev(pg, "addEventListener('keydown', e => { window.__pd = e.defaultPrevented; })")
    opened(pg); t1 = text(pg); d1 = ev(pg, "[ta.selectionStart, ta.selectionEnd, cur.hist.length, cur.redo.length]")
    KEYS = ['Meta+b', 'F12', 'Meta+l', 'Alt+l', 'Meta+z', 'Meta+Shift+z', 'Meta+d', 'Meta+k', 'Meta+x', 'Meta+/', 'Meta+v', 'Tab', 'Shift+Tab', 'Enter', 'Backspace', 'Alt+Backspace', 'Delete']
    def deaf(where):
        bad = []
        for k in KEYS:
            ev(pg, "(window.__pd = null, __did.length = 0)"); pg.keyboard.press(k); time.sleep(.05); r = ev(pg, "[__pd, [...__did], slabOn, [ta.selectionStart, ta.selectionEnd, cur.hist.length, cur.redo.length]]")
            if r != [True, [], True, d1] or text(pg) != t1: bad.append([k, r, text(pg) == t1])
        check(f'{where}: no key acts on the hidden file, all are taken', not bad, bad)
    deaf('the focus on the slab'); ev(pg, "document.activeElement.blur()"); deaf('the focus on the page')
    # in a window over it the keys of its field are its own; F12 and Live are still nobody's
    pg.keyboard.press('Meta+p'); time.sleep(.3); pg.keyboard.type('ab'); pg.keyboard.press('Backspace'); pg.keyboard.type('c'); ev(pg, "__did.length = 0"); [pg.keyboard.press(k) for k in ('F12', 'Meta+l', 'Alt+l')]; r = ev(pg, "[$('palIn').value, __did.length, slabOn]")
    pg.keyboard.press('Meta+z'); time.sleep(.1); r.append(ev(pg, "$('palIn').value !== 'ac'")); check('the palette over it: its field types and undoes, F12 and Live do nothing', r == ['ac', 0, True, True] and text(pg) == t1, r); pg.keyboard.press('Escape'); time.sleep(.2)
    pg.keyboard.press('Meta+s'); check('Cmd+S saves the file as before', waits(pg, "slabOn && !cur.dirty", 'the save', 4)); closed(pg)
    ev(pg, "(() => { for (const n of ['defOpen', 'liveToggle', 'histStep']) window[n] = window['__' + n]; })()"); pg.keyboard.press('Meta+z'); time.sleep(.2); check('closed: the keys of the editor work again', text(pg) != t1)
    # the open part (Ш3)
    pg.set_viewport_size({'width': 1440, 'height': 900}); open_file(pg, 'TaskQueue.ts'); pg.mouse.move(720, 20); opened(pg); time.sleep(.3)
    PANE = "(() => { const e = document.querySelector('#sb .sb-pan.in'); if (!e) return null; const r = e.querySelector('.sb-row'), t = r.querySelector('span'), h = e.querySelector('h2'); return { name: h.firstChild.data, sub: h.lastChild.textContent, line: t.textContent, n: +r.dataset.n, y: r.getBoundingClientRect().top, hy: h.getBoundingClientRect().top, fs: getComputedStyle(t).fontSize, lit: document.querySelectorAll('#sb .sb-card.lit[data-k=\"on\"]').length }; })()"
    def pane(): return ev(pg, PANE)
    def card(name): return ev(pg, f"(() => {{ const r = [...document.querySelectorAll('#sb .sb-card')].find(e => e.querySelector('b').textContent === '{name}').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
    def rest(x, y, s=.7): pg.mouse.move(x - 9, y); pg.mouse.move(x, y); time.sleep(s)
    if not ev(pg, "typeof slabDraw.heat === 'function'"): check('a part opens where the mouse rests', False, 'nothing opens'); done('slab')
    ys = ev(pg, "[...document.querySelectorAll('#sb .sb-card')].filter(e => e.getBoundingClientRect().left < 500).map(e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"); h0 = ev(pg, "slabDraw.st.heats")
    ev(pg, "(window.__op = 0, window.__mo = new MutationObserver(() => { if ($('sb').classList.contains('open')) __op++; }), __mo.observe($('sb'), { attributes: true, attributeFilter: ['class'] }))")
    pg.evaluate("async ys => { for (const [x, y] of ys) for (let k = 0; k < 6; k++) { const o = { clientX: x + k, clientY: y - 12 + k * 6, bubbles: true }; (document.elementFromPoint(o.clientX, o.clientY) || document.body).dispatchEvent(new MouseEvent('mousemove', o)); await new Promise(r => setTimeout(r, 16)); } document.body.querySelector('#sb').dispatchEvent(new MouseEvent('mousemove', { clientX: 720, clientY: 20, bubbles: true })); }", ys)   # in the page: the steps come in time on a slow machine too, the step off the last card as well: 150 ms on it is a stop
    pg.mouse.move(720, 20); time.sleep(.4); check('the mouse goes along the column with no stop: nothing opens', ev(pg, "__op") == 0 and pane() is None and ev(pg, "slabDraw.st.heats") == h0 and len(ys) > 4, ev(pg, "__op")); ev(pg, "__mo.disconnect()")
    rest(*card('run')); p = pane(); check('it rests on a card: that part, its name, its lines, its first line', p and p['name'] == 'run' and p['sub'] == '15 строк: 54–68' and p['n'] == 54 and p['line'] == 'private async run(id: string) {' and p['lit'] == 1, p)
    k = ev(pg, "(() => { const o = slab.me.parts[slab.me.cur], of = k => [...document.querySelectorAll(`#sb .sb-card.lit[data-k=\"${k}\"] b`)].map(e => e.textContent).sort(); return [of('rel'), of('by'), [...new Set(o.out.map(x => x[0].name))].sort(), o.inn.filter(q => !o.out.some(x => x[0] === q)).map(q => q.name).sort(), o.out.some(x => x[0].kind === 'im')]; })()")
    check('the cards it uses and those that use it are lit, never the imports', k[0] == k[2] and k[1] == k[3] and k[0] and k[1] and not k[4], k)
    time.sleep(3); n = ev(pg, "({...slabDraw.st})"); time.sleep(1); n1 = ev(pg, "({...slabDraw.st})"); check('open: a frame draws only what moves', n1['dusts'] > n['dusts'] + 3 and (n1['bases'], n1['heats']) == (n['bases'], n['heats']), [n, n1])
    check('one canvas of the open part has pixels', ev(pg, "[...document.querySelectorAll('#sb .sb-hot')].filter(c => c.width).length") == 1, ev(pg, "[...document.querySelectorAll('#sb .sb-hot')].map(c => [c.width, c.className, getComputedStyle(c).opacity])"))
    # the ring of the focus timer moves by a transition every second: not under the slab
    RUN = "(async () => { let n = 0; for (let i = 0; i < 12; i++) { n += document.getAnimations().filter(a => a.transitionProperty && a.playState === 'running' && a.effect.target.closest('#pomo')).length; await new Promise(r => setTimeout(r, 200)); } return n; })()"
    ev(pg, "pomoToggle()"); n = ev(pg, RUN); check('the focus timer goes: no transition runs in its ring under the slab', ev(pg, "!!pomo") and n == 0, n); ev(pg, "pomoToggle()")
    # another part: the old code goes out little by little, the new one is on the same height
    pg.mouse.move(*card('finish')); pg.mouse.move(*[v + 6 for v in card('finish')])
    o = ev(pg, "(async () => { const old = document.querySelector('#sb .sb-pan.in'), out = []; for (let i = 0; i < 120 && old.classList.contains('in'); i++) await new Promise(r => setTimeout(r, 10)); for (let i = 0; i < 28; i++) { out.push(+getComputedStyle(old).opacity); await new Promise(r => setTimeout(r, 70)); } return out; })()")
    mid = [v for v in o if .02 < v < .98]; time.sleep(.8); q = pane(); check('the old code goes out smoothly', len(mid) >= 2 and mid == sorted(mid, reverse=True) and o[-1] == 0, o)
    check('another part begins on the same height', q and q['name'] == 'finish' and abs(q['y'] - p['y']) <= 1 and abs(q['hy'] - p['hy']) <= 1, [p, q])
    # its place on the slab; a place the code does not cover
    at = ev(pg, "(() => { const p = slab.me.parts.find(p => p.name === 'cancel'), m = k => p.q.reduce((s, q) => s + q[k], 0) / 4; return [m(0), m(1)]; })()"); rest(*at); p = pane(); check('it rests on the place of a part on the slab: the same part', p and p['name'] == 'cancel' and p['n'] == 29, p)
    pg.mouse.click(*card('run')); time.sleep(.15); a = pane(); time.sleep(.6); b = pane(); pg.mouse.click(*card('run')); time.sleep(.3); check('one click on a card does nothing of its own', b['name'] == 'run' and pane() == b and ev(pg, "slabOn"), [a, b])
    row = lambda n: ev(pg, f"(() => {{ const r = document.querySelector('#sb .sb-pan.in .sb-row[data-n=\"{n}\"] span').getBoundingClientRect(); return [r.left, r.top + r.height / 2]; }})()")
    x, y = row(57); pg.mouse.move(x + 50, y, steps=8); time.sleep(1); pg.mouse.click(x + 50, y); time.sleep(.3); check('the mouse comes to the code and clicks once: the part stays, nothing else', pane() == b and ev(pg, "slabOn"), pane())
    # the code is selected: without the numbers; it holds the part till a click
    x1, y1 = row(59); pg.mouse.move(x + 1, y); pg.mouse.down(); pg.mouse.move(x + 90, y, steps=3); pg.mouse.move(x1 + 45, y1, steps=5); pg.mouse.up(); time.sleep(.2); t = ev(pg, "getSelection().toString()")
    check('the code is selected by the mouse, with no numbers of lines', [l.strip() for l in t.split('\n')][:2] == ['this.running++;', 'this.tell(id);'] and not any(str(n) in t for n in (57, 58, 59)), t)
    rest(*card('finish'), 1); a = pane(); rest(720, 890, 1); check('while it is selected the part neither changes nor closes', a == b and pane() == b and ev(pg, "getSelection().toString()") == t)
    # Alt+A: the selected code into the pocket, as from the editor
    pg.keyboard.press('Alt+a'); time.sleep(.3); c = ev(pg, "pocket.cards.map(c => [c.code, c.path, c.line])"); shown = ev(pg, "[...document.querySelectorAll('#pocket .pk-card pre')].map(e => e.textContent)")
    check('Alt+A: a card with that code, no numbers, the file and the line in the file', len(c) == 1 and c[0][0].split('\n')[:2] == ['this.running++;', 'this.tell(id);'] and c[0][1:] == ['TaskQueue.ts', 57] and not any(str(n) in c[0][0] for n in (57, 58, 59)) and len(shown) == 1 and shown[0].strip() == c[0][0], [c, shown])
    check('... the slab, the part and the selection stay, the file is as it was', ev(pg, "slabOn && !cur.dirty") and pane() == b and ev(pg, "getSelection().toString()") == t)
    rest(*card('finish'), 1); check('... and the mouse does not change the part', pane() == b)
    pg.mouse.click(720, 890); rest(*card('finish')); check('a click takes the selection off, the mouse opens again', ev(pg, "getSelection().isCollapsed") and pane()['name'] == 'finish')
    n = ev(pg, "pocket.cards.length"); a = pane(); pg.keyboard.press('Alt+a'); time.sleep(.2); check('Alt+A with nothing selected: no card, the slab and the part stay', ev(pg, "pocket.cards.length") == n and pane() == a and ev(pg, "slabOn"))
    pg.keyboard.press('Meta+p'); time.sleep(.3); pg.keyboard.press('Alt+a'); time.sleep(.2); check('... with the palette over it too: no line of the hidden caret', ev(pg, "pocket.cards.length") == n and ev(pg, "slabOn")); pg.keyboard.press('Escape'); time.sleep(.3)
    # two lines let go of below the code and beside it: still a card of the part's own lines
    pg.mouse.move(720, 20); rest(*card('run')); x, y = row(67); pg.mouse.move(x + 1, y, steps=5); pg.mouse.down(); pg.mouse.move(x + 60, y + 60, steps=8); pg.mouse.up(); time.sleep(.2); t = ev(pg, "getSelection().toString()"); pg.keyboard.press('Alt+a'); time.sleep(.2)
    c = ev(pg, "(c => [c.code, c.line, pocket.cards.length])(pocket.cards.at(-1))"); check('the mouse let go below the code: the card has what is selected', t.strip() and c[1] == 67 and c[2] == n + 1 and c[0].split() == t.split(), [t, c])
    # a card of the pocket over the column is dragged aside: the card under it opens again
    pg.mouse.click(720, 890); pg.mouse.move(720, 20); time.sleep(.9); BOX = "(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })(document.querySelector('#pocket .pk-card'))"
    under = "(() => { const k = document.querySelector('#pocket').contains.bind($('pocket')); for (const e of document.querySelectorAll('#sb .sb-card')) { const r = e.getBoundingClientRect(); for (const f of [.5, .7, .85]) { const x = r.left + r.width * f, y = r.top + r.height / 2; if (k(document.elementFromPoint(x, y))) return [e.querySelector('b').textContent, x, y]; } } return null; })()"
    u = ev(pg, under); check('a card of the pocket lies over a card of the column', u, ev(pg, BOX))
    if u:
        rest(u[1], u[2], 1); a = pane()
        for _ in range(ev(pg, "pocket.cards.length")):   # each of them that is in the way
            g = pg.evaluate("([x, y]) => { const e = document.elementFromPoint(x, y), c = e && e.closest('#pocket .pk-card'); if (!c) return null; const r = c.getBoundingClientRect(); return [r.left + 40, r.top + 9]; }", u[1:])
            if not g: break
            pg.mouse.move(*g); pg.mouse.down(); pg.mouse.move(g[0] - 200, g[1] + 200, steps=6); pg.mouse.move(420, 640, steps=6); pg.mouse.up(); time.sleep(.3)
        clear = pg.evaluate("([x, y]) => !$('pocket').contains(document.elementFromPoint(x, y))", u[1:]); pg.mouse.move(720, 20); time.sleep(.3); rest(u[1], u[2]); b = pane()
        check('it is dragged aside by the mouse, the card under it opens', a is None and clear and b and b['name'] == u[0] and ev(pg, "slabOn && pocket.cards.length > 0"), [u, a, clear, b])
    ev(pg, "pocketSet([])"); pg.mouse.move(720, 20); rest(*card('finish'))
    rest(720, 890, .3); a = pane(); time.sleep(.8); check('the mouse in an empty place: closed in .65 s, the cards as at rest', a and pane() is None and not ev(pg, "$('sb').classList.contains('open') || document.querySelector('#sb .sb-card.lit')"))
    time.sleep(.6); check('... and no canvas of it is kept', ev(pg, "[...document.querySelectorAll('#sb .sb-hot')].every(c => c.width === 0)"))
    # what waits (Ш5c): the cards come in the first frame, the letters of the slab in the next one; the selection of the hidden editor is let go of, not lost
    closed(pg); ev(pg, "(ta.focus(), ta.setSelectionRange(40, 90, 'backward'), window.__let = 0, window.__rar = Selection.prototype.removeAllRanges, Selection.prototype.removeAllRanges = function () { if (document.activeElement !== ta) __let++; return __rar.call(this); }, 0)")
    r = ev(pg, "(async () => { const n = slabDraw.st.inks, f = () => new Promise(r => requestAnimationFrame(r)); slab.on(); const o = [document.querySelectorAll('#sb .sb-card').length, slabDraw.st.inks - n, __let]; await f(); o.push(slabDraw.st.inks - n); await f(); await f(); return [...o, slabDraw.st.inks - n]; })()")
    check('the first frame has the cards, the letters of the slab are drawn in the next one, once', r[0] > 5 and r[1] == 0 and r[3] == 0 and r[4] == 1, r); check('the hidden editor keeps no selection the browser would look for in every frame', r[2] == 1, r)
    r = ev(pg, "(() => { const n = slabDraw.st.inks; slab.off(); slab.on(); slab.off(); return n; })()"); time.sleep(.2); check('opened and closed at once: no letters are drawn after', ev(pg, "slabDraw.st.inks") == r and ev(pg, OFF))
    check('closed: the selection in the editor is as it was', ev(pg, "document.activeElement === ta && [ta.selectionStart, ta.selectionEnd, ta.selectionDirection].join() === '40,90,backward'"), ev(pg, "[ta.selectionStart, ta.selectionEnd, ta.selectionDirection]")); ev(pg, "(Selection.prototype.removeAllRanges = __rar, 0)"); opened(pg); time.sleep(.3)
    # the arrows; the mouse stands in the empty place and does not close what they open
    names = ev(pg, "slab.me.parts.map(p => [p.name, p.c])"); L = sum(1 for n in names if n[1] == 0); cur = lambda: ev(pg, "slab.me.cur"); got = []
    for k in ('ArrowDown', 'ArrowDown', 'ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowRight', 'ArrowLeft'): pg.keyboard.press(k); got.append(cur())
    check('the arrows: down, up and round the ends, to the other side and back', got[:5] == [0, 1, 0, len(names) - 1, 0] and got[5] >= L and got[6] == 0, [got, L]); time.sleep(1); check('... and the part stays under a still mouse', cur() == 0 and pane())
    # the letters are the editor's
    a = pane(); pg.evaluate("(() => { const l = document.getElementById('hl'); document.getElementById('ed').style.fontSize = '17px'; for (const e of [l, ta]) e.style.fontSize = '17px'; measure(); draw(); })()"); time.sleep(.3); b = pane(); f = ev(pg, "getComputedStyle(document.documentElement).getPropertyValue('--code-fs')")
    check('another size of the code in the editor: here too, at once, the part stays', a and b and b['fs'] == f.strip() == '17px' != a['fs'] and b['name'] == a['name'] and b['y'] == a['y'], [a, b, f]); pg.evaluate("(() => { document.getElementById('ed').style.fontSize = ''; for (const e of [document.getElementById('hl'), ta]) e.style.fontSize = ''; measure(); draw(); })()")
    # two clicks on a line
    rest(*card('run')); x, y = row(62); pg.mouse.move(x + 60, y, steps=6); pg.mouse.dblclick(x + 60, y); time.sleep(.3)
    check('two clicks on a line: the slab closes, the caret is on that line and seen, the code has the focus', ev(pg, OFF + " && document.activeElement === ta && lineAt(ta.selectionStart) === 61 && ta.selectionStart === ta.selectionEnd && getSelection().toString() === '' && rowOf(61) * LH >= edBody.scrollTop && rowOf(61) * LH < edBody.scrollTop + edBody.clientHeight"), ev(pg, "[slabOn, lineAt(ta.selectionStart), document.activeElement.id]"))
    # ... with a folded block above that line; on the number; on the second half of a line that is carried over
    AT = "n => slabOn ? 'open' : [lineAt(ta.selectionStart) + 1, rowOf(n - 1) * LH >= edBody.scrollTop && rowOf(n - 1) * LH < edBody.scrollTop + edBody.clientHeight]"
    a = ev(pg, "(() => { const i = lineAt(ta.value.indexOf('cancel(')); if (!foldToggle(i)) return 0; draw(); return FOLD.list[0].n; })()"); opened(pg); rest(*card('run')); x, y = row(62); pg.mouse.move(x + 60, y, steps=6); pg.mouse.dblclick(x + 60, y); time.sleep(.3); r = pg.evaluate(AT, 62)
    check('two clicks with a folded block above: that line of the file, seen, the block stays folded', a > 0 and r == [62, True] and ev(pg, "FOLD.list.length === 1 && rowOf(61) < 61"), [a, r]); ev(pg, "(foldAll(), draw())")
    opened(pg); rest(*card('run')); x, y = row(60); pg.mouse.move(x + 60, y, steps=6); x = ev(pg, "document.querySelector('#sb .sb-pan.in .sb-row[data-n=\"60\"]').getBoundingClientRect().left + 50"); pg.mouse.move(x, y, steps=4); pg.mouse.dblclick(x, y); time.sleep(.3); r = pg.evaluate(AT, 60); check('two clicks on the number of a line: that line', r == [60, True], r)
    open_file(pg, 'wrap.ts'); opened(pg); rest(*card('far')); q = ev(pg, "(r => [r.left, r.top, r.bottom, LH])(document.querySelector('#sb .sb-pan.in .sb-row[data-n=\"6\"] span').getBoundingClientRect())"); pg.mouse.move(q[0] + 80, q[2] - q[3] / 2, steps=6); pg.mouse.dblclick(q[0] + 80, q[2] - q[3] / 2); time.sleep(.3); r = pg.evaluate(AT, 6)
    check('two clicks on the carried half of a long line: that line', q[2] - q[1] > q[3] * 1.5 and r == [6, True], [q, r])
    # ten short stops on different cards, then Esc
    open_file(pg, 'NotePanel.tsx'); opened(pg); xy = ev(pg, "[...document.querySelectorAll('#sb .sb-card')].slice(0, 10).map(e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"); seen = set(); ev(pg, "window.__cv = [...document.querySelectorAll('#sb canvas')]")
    for x, y in xy: rest(x, y, .22); seen.add(ev(pg, "slab.me.cur"))
    r = ev(pg, "[document.querySelectorAll('#sb .sb-pan').length, slab.me.parts.length, document.querySelectorAll('#sb .sb-pan.in').length, document.querySelectorAll('#sb canvas').length]"); pg.keyboard.press('Escape'); time.sleep(.1)
    check('ten short stops, then Esc: no canvas and no timer of it, no more blocks of code than parts', len(xy) == 10 and len(seen) >= 8 and r[0] <= r[1] and r[2] == 1 and r[3] == 6 and ev(pg, OFF + " && __cv.every(c => !c.width)"), [r, sorted(seen)]); time.sleep(1); check('... a second later too', ev(pg, OFF + " && __cv.every(c => !c.width)"))
    # long code: the wheel, over the card too; the name stands
    open_file(pg, 'long.ts'); pg.mouse.move(720, 20); opened(pg); time.sleep(.2)
    GO = "(() => { const at = () => { const e = slab.me.pans[slab.me.cur], p = e.lastChild; return [p.children.length, e.offsetHeight, e.classList.contains('long'), p.scrollHeight > p.clientHeight]; }, to = i => { while (slab.me.cur !== i) slab.key(new KeyboardEvent('keydown', { key: 'ArrowDown' })); }, big = slab.me.parts.findIndex(p => p.name === 'huge'); to(big); const a = at(); to((big + 1) % slab.me.parts.length); return [big, a]; })()"
    big, a = ev(pg, GO); time.sleep(.5); n = ev(pg, f"slab.me.pans[{big}].lastChild.children.length"); check('long code opens with the lines that are seen, no more; left at once, the rest is not made', 40 <= a[0] <= 60 and a[2] and a[3] and n == a[0], [a, n])
    rest(*card('huge')); wait(pg, "slab.me.pans[slab.me.cur].lastChild.children.length === slab.me.parts[slab.me.cur].L.length", 'all the lines'); b = ev(pg, "(() => { const e = slab.me.pans[slab.me.cur], p = slab.me.parts[slab.me.cur], r = [...e.lastChild.children]; return [r.length, e.offsetHeight, r.every((x, k) => +x.dataset.n === p.a + k + 1 && x.textContent === p.L[k]), slab.me.fl]; })()")
    check('... opened again: all of them come, in their order, the height is the same', b == [152, a[1], True, 0], [a, b])
    a = pane(); h = ev(pg, "slabDraw.st.heats"); pg.mouse.wheel(0, 700); time.sleep(.5); b = pane(); check('long code: the wheel over its card scrolls it, the name stands, its threads follow', a and b and b['y'] < a['y'] - 300 and b['hy'] == a['hy'] and ev(pg, "slabDraw.st.heats") > h, [a, b])
    x, y = 720, 300; pg.mouse.move(x, y, steps=5); time.sleep(.3); pg.mouse.wheel(0, 200); time.sleep(.5); c = pane(); check('... and over the code', c['y'] < b['y'] - 100, [b, c]); check('long code comes down on the slab: it steps back', ev(pg, "$('sb').classList.contains('over')"))
    f = frames(pg); check('open: no frame but its own', set(f) == {'slabFrame'}, f); check('Esc closes the slab at once with a part open', closed(pg)); f = frames(pg); check('closed: no frame of it', 'slabFrame' not in f, f)
    # an element deep in the markup: its code begins where that of any other part does; the colours are the mock-up's
    open_file(pg, 'NotePanel.tsx'); opened(pg)
    LEFT = "(() => { const s = document.querySelector('#sb .sb-pan.in .sb-row span'), w = document.createTreeWalker(s, 4); let n; while ((n = w.nextNode()) && !n.data.trim()); const r = document.createRange(), k = n.data.search(/\\S/); r.setStart(n, k); r.setEnd(n, k + 1); return Math.round(r.getBoundingClientRect().left - s.closest('.sb-pan').getBoundingClientRect().left); })()"
    TONE = "t => { const w = document.createTreeWalker(document.querySelector('#sb .sb-pan.in pre'), 4); let n; while (n = w.nextNode()) if (n.data.trim() === t) return getComputedStyle(n.parentNode).color; return null; }"
    def part(code): return pg.evaluate("c => { const p = slab.me.parts.find(p => p.L.some(l => l.includes(c))), e = document.querySelectorAll('#sb .sb-card')[slab.me.parts.indexOf(p)].getBoundingClientRect(); return [e.left + e.width / 2, e.top + e.height / 2]; }", code)
    for w, h in ((839, 657), (1440, 900)):
        n = ev(pg, 'slabDraw.st.bases'); pg.set_viewport_size({'width': w, 'height': h}); waits(pg, f'slabDraw.st.bases > {n}', 'the new size', 8); time.sleep(.2); pg.mouse.move(w / 2, 20); rest(*part('useEffect(')); a, x0 = pane(), ev(pg, LEFT); rest(*part('<article')); b, x1 = pane(), ev(pg, LEFT)
        check(f'{w}×{h}: «article» is its own 11 lines, its code begins on the same left edge', b and b['name'] == 'article' and b['sub'] == '11 строк: 107–117' and x0 == x1, [a, b, x0, x1])
    gold, violet, orange = 'rgb(240, 205, 142)', 'rgb(201, 162, 255)', 'rgb(255, 185, 131)'
    got = {t: pg.evaluate(TONE, t) for t in ('<article', '<h4', '</h4', '<Button', '60')}; check('the name of a tag is gold with its bracket, a number orange', got == {'<article': gold, '<h4': gold, '</h4': gold, '<Button': gold, '60': orange}, got)
    got = ev(pg, "slabDraw.toks('<b>text</b> <Foo.Bar x={a < b}>', 0, langOf('a.tsx')).filter(t => t[1] === 't').map(t => t[0])"); check('a closing tag right after a word, a name with a dot', got == ['<b', '</b', '<Foo.Bar'], got)
    for l in ('const m = new Map<string, Task>();', 'if (a < b) {'): got = ev(pg, f"slabDraw.toks({json.dumps(l)}, 0, langOf('a.tsx'))"); check(f'no name of a tag in «{l}»', got and not any(t[1] == 't' and t[0].startswith('<') for t in got), got)   # `string` and `Task` are gold as types; a tag is one piece with its `<`
    for l in ("const s = 'a null b';", 'const s = "null";', 'const s = `null`;', 'go(); // a null b', 'go(); /* null */'):
        got = [t for t in ev(pg, f"slabDraw.toks({json.dumps(l)}, 0, langOf('a.tsx'))") if 'null' in t[0]]; check(f'null is not a word of the language in «{l}»', got and all(t[1] != 'k' for t in got), got)
    rest(*part('| null>')); got = pg.evaluate(TONE, 'null'); check('null is violet, as the words of the language', got == violet, got)
    rest(*part('PAGE = ')); got = pg.evaluate(TONE, 'PAGE'); check('a name in capitals is gold', got == gold, got); closed(pg)
    # other files
    for name, least in (('TaskQueue.ts', 5), ('big.ts', 60), ('main.go', 3), ('notes.txt', 1)):
        open_file(pg, name); ok = opened(pg); r = ev(pg, "[document.querySelectorAll('#sb .sb-card').length, slabDraw.st.threads]"); check(f'{name}: opens, no more than 600 threads', ok and r[0] >= least and 0 < r[1] <= 600, r); closed(pg)
    open_file(pg, 'empty.ts'); pg.keyboard.press('Alt+e'); time.sleep(.3); check('an empty file: the slab with no card, no error', ev(pg, "slabOn")); check('... and Esc', closed(pg))
    # the letters on the cards: px on the screen, where a name begins (the camera makes the far ones smaller); 31 parts, two of the names long
    LET = """(() => { const o = [...document.querySelectorAll('#sb .sb-card')].map(e => { const b = e.querySelector('b'), u = e.querySelector('u'), m = new DOMMatrix(getComputedStyle(e).transform), P = y => { const q = m.transformPoint(new DOMPoint(b.offsetLeft, y)); return [q.x / q.w, q.y / q.w]; }, y = b.offsetTop + b.offsetHeight / 2, A = P(y - .5), B = P(y + .5), r = e.getBoundingClientRect();
      return { n: b.textContent, px: parseFloat(getComputedStyle(b).fontSize) * Math.hypot(A[0] - B[0], A[1] - B[1]), l: r.left, r: r.right, t: r.top, b: r.bottom, free: u.offsetLeft + 26 - b.offsetLeft - b.offsetWidth }; });
      const L = o.filter(x => x.l + x.r < innerWidth), R = o.filter(x => x.l + x.r >= innerWidth), q = slabDraw.room(), px = o.map(x => x.px); return { n: [L.length, R.length], mean: px.reduce((a, b) => a + b, 0) / px.length, least: Math.min(...px), top: Math.min(L[0].px, R[0].px), code: q.x1 - q.x0, clear: Math.max(...L.map(x => x.r)) < q.x0 && Math.min(...R.map(x => x.l)) > q.x1, inside: o.every(x => x.l >= 0 && x.t >= 0 && x.r <= innerWidth && x.b <= innerHeight), cut: o.filter(x => x.free < 0).map(x => x.n) }; })()"""
    open_file(pg, 'many.ts')
    for w, h in ((1728, 1000), (1728, 800), (864, 1000), (864, 800)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3); opened(pg); time.sleep(.3); r = ev(pg, LET); closed(pg)
        if w == 1728: check(f'{w}×{h}: the letters of the cards are about 13 px, the code has 700 px', 12.5 <= r['mean'] <= 13.5 and r['least'] >= 11 and r['code'] >= 700, r)
        else: check(f'{w}×{h}: the letters of the cards are 11 px, where the card has the place', r['top'] >= 10.99 and r['mean'] >= 10.5, r)
        check(f'{w}×{h}: 15 cards and more in a column are in the window, clear of the code; no name goes under its number', min(r['n']) >= 15 and r['inside'] and r['clear'] and not r['cut'], r)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3)
    # a light theme
    open_file(pg, 'NotePanel.tsx'); ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'пыль'))"); wait(pg, "document.documentElement.hasAttribute('data-light')", 'the light theme'); time.sleep(.4)
    check('a light theme: the same dark view, not inverted', opened(pg) and ev(pg, "getComputedStyle($('sb')).filter") == 'none'); check('... and Esc', closed(pg))
    check('console clean', not pg.errs, pg.errs); pg.close()
    pg = page(br, srv.url, SPY + ';' + STILL); ready(pg); open_file(pg, 'NotePanel.tsx'); check('«reduce motion»: it opens and has no frame', opened(pg) and 'slabFrame' not in frames(pg, .5)); check('console clean there', not pg.errs, pg.errs); pg.close()
done('slab')
