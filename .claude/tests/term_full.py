# Full-screen programs in the terminal (step 4 of "Настоящий zsh"): real vim, git commit with an editor, git log in less. The panel grows for
# the second screen and comes back, the code stays in sight, Esc stays in vim, half a frame (?2026) is not shown, the caret has the shape the
# program asked for, and no vim outlives the tab or the server.
#   python3 .claude/tests/term_full.py        SHOT=<folder>: the pictures vim-before.png and vim.png
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# neither the owner's git settings nor a pager of the one who runs the test
for k in ('PAGER', 'GIT_PAGER', 'GIT_EDITOR', 'EDITOR', 'VISUAL', 'LESS', 'BEACON_TERM'): os.environ.pop(k, None)
os.environ['GIT_CONFIG_GLOBAL'] = os.devnull
from beacon_test import *
from term_orphan import tree, alive, gone_within, reap

VIM = 'vim -u NONE -N'
CODE = ''.join(f'function step{i}(a: number) {{ return a * {i}; }}\n' for i in range(1, 41))
BOX = """(() => { const t = document.getElementById('term').getBoundingClientRect(), e = document.querySelector('.ed').getBoundingClientRect(), r = tm.v.root.getBoundingClientRect(), l = [...document.querySelectorAll('#tmLog .v-r')];
  return { w: Math.round(t.width * 10) / 10, left: t.left, ed: e.right, edw: Math.round(e.width), cols: tm.m.cols, rows: tm.m.rows.length, cell: document.querySelector('#term .tp').getBoundingClientRect().width / 100, root: r.width,
    drawn: l.length, over: tm.m.alt ? Math.max(0, l[l.length - 1].getBoundingClientRect().bottom - t.bottom, t.top - l[0].getBoundingClientRect().top) : 0, wide: document.getElementById('term').classList.contains('alt') }; })()"""
FRAMES = 'async n => { for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame); }'
LOG = "[...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent.trimEnd())"
def box(pg): return pg.evaluate(BOX)
def frames(pg, n=3): pg.evaluate(FRAMES, n)
def log(pg): frames(pg); return pg.evaluate(LOG)
def row(pg, n): return pg.evaluate('n => tm.m.text(tm.m.rows.at(n))', n)
def at(pg): return pg.evaluate('(c => [c.x, c.y])(tm.m.cursor())')
def caret(pg, cond): return waits(pg, f'(c => {cond})(tm.m.cursor())', 'the caret of vim')
def turned(pg, was): return waits(pg, f'tm.m.text(tm.m.rows[0]) !== {json.dumps(was)}', 'another page', 4)
def field(pg): return pg.evaluate("document.activeElement === document.getElementById('tmIn')")
def keys(pg, s): pg.keyboard.type(s)
# No fixed pauses for what the page or vim does by itself: under load the page may stand for a second or two, and a pause ends before the panel is
# fitted. The size: a frame (resize and ResizeObserver come with it), 200 ms of the page's own timers (tmRefit and tmWide wait 120), a frame again,
# until two looks in a row are the same, the grid of the model is the one that fits, and every row is drawn
SETTLED = """async () => { const f = %s, look = () => { const g = tm.v.size(), t = document.getElementById('term').classList; return g && g.cols === tm.m.cols && g.rows === tm.m.rows.length && t.contains('alt') === tm.m.alt &&
    (!tm.m.alt || document.querySelectorAll('#tmLog .v-r').length === g.rows) && JSON.stringify(%s); };
  const end = performance.now() + 15000; let was = false; while (performance.now() < end) { await f(2); await new Promise(r => setTimeout(r, 200)); await f(2); const now = look(); if (now && now === was) return true; was = now; } return false; }""" % (FRAMES, BOX)
def settled(pg): return pg.evaluate(SETTLED)
def ended(pg, t=8): return waits(pg, '!tm.busy && !tm.m.alt', 'the prompt', t)
def vim(pg, args):
    """vim is up, the panel has grown and vim has drawn itself for the new size."""
    term_run(pg, VIM + ' ' + args, end=False); ok = waits(pg, 'tm.m.alt', 'the second screen')
    waits(pg, "$('term').classList.contains('alt') && tm.m.cols > 80", 'the panel to grow', 3); settled(pg); waits(pg, "tm.m.text(tm.m.rows.at(-2)) !== ''", 'vim to draw itself', 4); return ok
def quit_vim(pg): key(pg, 'Escape'); keys(pg, ':q!\r'); return ended(pg)
def git(d, *a): return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=d, capture_output=True, text=True).stdout

def place(pg, s):
    term_run(pg, 'echo прошлый; seq 1 60; echo вывод'); was, text = box(pg), log(pg)
    check('vim opens', vim(pg, 'note.txt')); b = box(pg); print('      before', was, '\n      in vim', b)
    check('the panel has grown to about 100 characters, no more than 46vw', b['w'] > was['w'] + 40 and 95 <= b['cols'] <= 104 and b['w'] <= 1440 * .46 + .5, (was, b))
    veil = "(c => [c.backgroundColor, c.backdropFilter])(getComputedStyle($('term')))"; r = ev(pg, veil); alpha = float(r[0].split(',')[3].rstrip(')')) if r[0].count(',') == 3 else 1
    check('a dark veil under the program, the scene is seen through it, no blur', .3 < alpha < .9 and r[1] == 'none', r)
    check('more rows, all of them inside the panel', b['rows'] > was['rows'] + 5 and b['drawn'] == b['rows'] and b['over'] < 1, b)
    check('the code is not covered and still in sight', b['ed'] <= b['left'] and b['edw'] > 400, b)
    check('vim draws for that very size', row(pg, -2) == '~' and row(pg, -1) != '~', [row(pg, -2), row(pg, -1)])
    now = log(pg); check('the past is not seen under vim, nothing to scroll', not any('вывод' in l for l in now), now[:3])
    pg.mouse.move(b['left'] + 60, 200); pg.mouse.wheel(0, -400); time.sleep(.2)
    r = ev(pg, "[$('term').scrollTop, getComputedStyle($('term')).getPropertyValue('--top').trim()]"); check('the wheel does not move the panel, no fade at its top', r[0] < 2 and r[1] in ('', '0px'), r)
    # looked at after every drawing: a flash or noise that has passed by the time of the question counts too
    pg.evaluate('''() => { const log = document.getElementById('tmLog'); window.__fx = [0, 0, 0]; window.__fxo = new MutationObserver(() => { __fx[0]++; if (log.querySelector('.new')) __fx[1]++;
      if (![...log.querySelectorAll('.v-r')].every((e, i) => e.textContent.trimEnd() === tm.m.text(tm.m.rows[i]))) __fx[2]++; }); __fxo.observe(log, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class'] }); }''')
    keys(pg, 'ihello'); ok = waits(pg, "document.querySelector('#tmLog .v-r').textContent.trimEnd() === 'hello'", 'hello on the screen'); frames(pg); r = pg.evaluate('(__fxo.disconnect(), __fx)')
    check('no flash and no decoding on the second screen', ok and r[0] > 0 and r[1:] == [0, 0], (ok, r))
    key(pg, 'Escape'); check('Esc stays in vim', field(pg) and ev(pg, 'tm.m.alt'))
    keys(pg, ':wq\r'); check('vim ends', ended(pg)); settled(pg); f = os.path.join(s.dir, 'note.txt')
    check('the file is written', os.path.exists(f) and open(f).read() == 'hello\n')
    b = box(pg); check('the width, the rows and the code are back', all(b[k] == was[k] for k in ('w', 'cols', 'rows', 'ed')) and not b['wide'], (was, b))
    r = ev(pg, veil); check('no veil on the main screen', r[0] == 'rgba(0, 0, 0, 0)', r)
    now = log(pg); n = len([l for l in text if l]); check('the past output is in its place', [l for l in now if l][:n - 1] == [l for l in text if l][:n - 1], (text[-4:], now[-6:]))
    r = [l for l in now if l][n - 1:]; check('after it only the command and the prompt', len(r) == 2 and r[0].endswith('note.txt') and r[1].endswith('❯'), r)
    r = ev(pg, "(b => b.scrollHeight - b.scrollTop - b.clientHeight)($('term'))"); check('the end is in sight', r < 8, r)
    term_run(pg, 'stty size'); check('the shell knows the size too', f"{b['rows']} {b['cols']}" in log(pg), log(pg)[-3:])

    # a flash of the second screen, and a reader who was up in the past
    pg.evaluate("() => { window.__wide = 0; new MutationObserver(() => { if (document.getElementById('term').classList.contains('alt')) __wide++; }).observe(document.getElementById('term'), { attributes: true, attributeFilter: ['class'] }); }")
    term_run(pg, r"printf '\e[?1049h'; sleep .03; printf '\e[?1049l'"); time.sleep(.3); check('a flash of the second screen does not move the code', ev(pg, '__wide') == 0)
    # the program waits for the test (files, not keys: a key leads the reader down), not the test for the program
    go = os.path.join(tempfile.mkdtemp(dir=TMP), 'go'); step = lambda n: f"until [ -e {go}{n} ]; do sleep .05; done"
    term_run(pg, step(1) + r"; printf '\e[?1049hx'; " + step(2) + r"; printf '\e[?1049l'; sleep .5", end=False); ev(pg, "$('term').scrollTop = 300"); frames(pg); open(go + '1', 'w').close()
    mid = waits(pg, "tm.m.alt && $('term').classList.contains('alt')", 'the panel to grow') and settled(pg); open(go + '2', 'w').close(); ended(pg); settled(pg)
    r = ev(pg, "$('term').scrollTop"); check('the reader is back where they were', mid and abs(r - 300) < 2, (mid, r)); ev(pg, 'tm.v.bottom()')

def moving(pg):
    vim(pg, 'code.ts'); a = at(pg); key(pg, 'ArrowDown'); key(pg, 'ArrowDown'); key(pg, 'ArrowRight'); caret(pg, 'c.x === 1 && c.y === 2'); b = at(pg)
    check('the arrows move the caret of vim', a == [0, 0] and b == [1, 2], (a, b))
    key(pg, 'End'); caret(pg, 'c.x > 30'); c = at(pg); key(pg, 'Home'); caret(pg, 'c.x === 0'); d = at(pg); check('End and Home', c[0] > 30 and d == [0, 2], (c, d))
    keys(pg, ':set nowrap\r'); a = row(pg, 0); key(pg, 'PageDown'); turned(pg, a); settled(pg); b = row(pg, 0); key(pg, 'PageUp'); turned(pg, b); settled(pg); c = row(pg, 0)
    check('PgDn and PgUp', a == c != b and 'step' in b, (a, b, c))
    key(pg, 'Alt+t', .4); check('Alt+T leads from vim to the code', ev(pg, "document.activeElement === $('ta') && $('term').hidden"))
    key(pg, 'Alt+t', .4); check('and back: vim is as it was', field(pg) and ev(pg, "!$('term').hidden && tm.m.alt") and row(pg, 0) == c, row(pg, 0))
    # fonts: the shortest and the longest name; in each the panel fits its characters
    order = pg.evaluate("[...FONTS.keys()].sort((a, b) => FONTS[a][0].length - FONTS[b][0].length)"); was = ev(pg, 'fi')
    for i in (order[0], order[-1], was):
        pg.evaluate('i => setFont(i)', i); settled(pg); b = box(pg)
        check(f'font {pg.evaluate("i => FONTS[i][0]", i)}: about 100 characters or 46vw, vim fits, the code is free', (95 <= b['cols'] or abs(b['w'] - 1440 * .46) < 1) and b['cols'] * b['cell'] <= b['root'] + .5 and b['over'] < 1 and b['ed'] <= b['left'] and row(pg, -2) != '', b)
    pg.set_viewport_size({'width': 1000, 'height': 800}); settled(pg); b = box(pg); check('a window of 1000: not over 46vw, the code is free', b['wide'] and b['w'] <= 460.5 and b['ed'] <= b['left'] and b['over'] < 1, b)
    pg.set_viewport_size({'width': 1440, 'height': 900}); settled(pg); check('vim quits', quit_vim(pg)); settled(pg)

def narrow(pg):
    """The panel grows only as far as the code keeps 380 px, and is never narrower than without a program."""
    usual = {}; got = {}; sizes = (1440, 1200, 1000, 900, 861)
    for w in sizes: pg.set_viewport_size({'width': w, 'height': 900}); settled(pg); usual[w] = box(pg)
    pg.set_viewport_size({'width': 1440, 'height': 900}); settled(pg); vim(pg, 'code.ts')
    for w in sizes: pg.set_viewport_size({'width': w, 'height': 900}); settled(pg); got[w] = box(pg); print(f"      {w}: the panel {usual[w]['w']} -> {got[w]['w']}, {got[w]['cols']} columns, the code {usual[w]['edw']} -> {got[w]['edw']}")
    check('1440: the panel is 100 characters as before', got[1440]['cols'] == 100 and abs(got[1440]['w'] - 541) <= 2, got[1440])
    check('the code is 380 at least, or as wide as without vim', all(got[w]['edw'] >= min(380, usual[w]['edw']) for w in sizes) and got[1000]['edw'] >= 380, {w: got[w]['edw'] for w in sizes})
    check('the panel is never narrower than usual, and does grow at 1000', all(got[w]['w'] >= usual[w]['w'] for w in sizes) and got[1000]['w'] > usual[1000]['w'], {w: got[w]['w'] for w in sizes})
    check('vim fits the panel at any width', all(b['wide'] and b['cols'] * b['cell'] <= b['root'] + .5 and b['over'] < 1 and b['ed'] <= b['left'] for b in got.values()), got)
    pg.set_viewport_size({'width': 1440, 'height': 900}); settled(pg); quit_vim(pg); settled(pg)

def looks(pg):
    st = "(e => { const c = getComputedStyle(e); return [c.backgroundColor, c.boxShadow, c.animationName]; })(document.querySelector('#term .tc span'))"
    def shape(n): pg.evaluate("n => tm.v.feed('\\x1b[' + n + ' q')", n); frames(pg); return pg.evaluate(st)
    pg.focus('#tmIn'); own = pg.evaluate(st); got = {n: shape(n) for n in (1, 2, 3, 4, 5, 6, 0)}; clear = 'rgba(0, 0, 0, 0)'
    check('the bar and the underline are thin, each its own', all(got[n][0] == clear and 'inset' in got[n][1] for n in (3, 4, 5, 6)) and got[4][1] != got[6][1], got)
    check('a block for 1 and 2, ours again for 0', got[2][0] == 'rgb(125, 255, 154)' and got[0][2] == own[2], got)
    check('the odd ones blink, the even ones do not', all(got[n][2] != 'none' for n in (1, 3, 5)) and all(got[n][2] == 'none' for n in (2, 4, 6)), got)
    pg.emulate_media(reduced_motion='reduce'); got = {n: shape(n)[2] for n in (0, 1, 3, 5)}; pg.emulate_media(reduced_motion='no-preference'); shape(0)
    check('reduced motion: no shape of the caret blinks', set(got.values()) == {'none'}, got)
    # half a frame: the clock stands, or a slow machine would let the limit of 150 ms pass
    pg.evaluate('window.__w = tmWiden, tmWiden = () => {}')   # no program here: zsh, told of a new size, would draw its prompt over the picture
    half = pg.evaluate("""async () => { const f = %s, P = Performance.prototype.now, t = performance.now(); const c = document.querySelector('#term .tc'), was = c.style.transform; performance.now = () => t;
      tm.v.feed('\\x1b[?2026h\\x1b[?1049h\\x1b[2J\\x1b[5;9HПОЛОВИНА'); await f(5); const a = [document.getElementById('tmLog').textContent.includes('ПОЛОВИНА'), document.querySelectorAll('#tmLog .v-r').length === tm.m.rows.length && tm.m.rows.length === 0, c.style.transform === was];
      tm.v.feed(' КАДРА\\x1b[?2026l'); await f(5); delete performance.now; return [...a, document.getElementById('tmLog').textContent.includes('ПОЛОВИНА КАДРА')]; }""" % FRAMES)
    check('half a frame is not drawn, neither its rows nor the caret', half == [False, False, True, True], half)
    pg.evaluate("tm.v.feed('\\x1b[?1049l')"); time.sleep(.4); pg.evaluate('tmWiden = __w')
    pg.evaluate("async () => { const f = " + FRAMES + ", t = performance.now(); performance.now = () => t; tm.v.feed('\\x1b[?2026h\\r\\nХВОСТ'); await f(5); delete performance.now; }"); check('a frame never finished is shown by itself', waits(pg, "$('tmLog').textContent.includes('ХВОСТ')", 'the tail', 2)); pg.evaluate("tm.v.feed('\\x1b[?2026l')")
    # the model: a cursor kept by a program that is gone; one kept with ?6 comes back into the region
    r = pg.evaluate("""() => { const m = termScreen(20, 10), at = () => (c => [c.x, c.y])(m.cursor()); m.feed('\\x1b[?1049h\\x1b[3;8r\\x1b[?6h\\x1b[4;4H\\x1b7\\x1b[?1049l\\x1b[?1049h\\x1b8'); const a = at(); m.feed('\\x1b[2;1H'); const b = at();
      const n = termScreen(20, 10); n.feed('\\x1b[?1049h\\x1b[4;4H\\x1b7\\x1b[?1049l\\x1b[!p\\x1b[?47h\\x1b8'); const d = (c => [c.x, c.y])(n.cursor());
      const k = termScreen(20, 10); k.feed('\\x1b[?6h\\x1b[2;3H\\x1b7\\x1b[5;8r\\x1b8'); return [a, b, d, (c => [c.x, c.y])(k.cursor())]; }""")
    check('ESC 8 without ESC 7 does not bring the cursor of another program; with ?6 it stays in the region', r == [[0, 0], [0, 1], [0, 0], [2, 4]], r)

def with_git(pg, s):
    open(os.path.join(s.dir, 'code.ts'), 'a').write('// ещё\n'); n = len(git(s.dir, 'log', '--format=%h').split())
    term_run(pg, 'git commit -a', end=False); ok = waits(pg, "tm.m.alt && $('term').classList.contains('alt')", 'the editor', 6); check('git commit without -m opens the editor', ok)
    if ok: settled(pg); keys(pg, 'ifrom vim'); key(pg, 'Escape'); keys(pg, ':wq\r')
    ended(pg); r = git(s.dir, 'log', '--format=%s').splitlines(); check('after :wq the commit is there', len(r) == n + 1 and r[0] == 'from vim', r[:2])
    settled(pg); term_run(pg, 'clear'); was = box(pg); ev(pg, '__wide = 0'); term_run(pg, 'git log', end=False)
    ok = waits(pg, "tm.busy && tm.m.text(tm.m.rows.at(-1)) === ':'", 'less', 5); check('git log waits in less', ok); a = row(pg, 0); key(pg, 'Space'); turned(pg, a); b = row(pg, 0); mid = box(pg)
    check('a space turns the page', ok and a != b, (a, b)); check('the code has not moved for it', ev(pg, '__wide') == 0 and mid['ed'] == was['ed'] and mid['w'] == was['w'], (was, mid))
    keys(pg, 'q'); check('q leaves it', ended(pg, 4))
    term_run(pg, 'less code.ts', end=False); ok = waits(pg, "tm.m.alt && $('term').classList.contains('alt')", 'less', 4); settled(pg); a = row(pg, 0); key(pg, 'Space'); turned(pg, a); b = row(pg, 0); keys(pg, 'q')
    check('less of a file: the second screen, a page, q', ok and a.startswith('function step1(') and a != b and ended(pg, 4), (a, b)); settled(pg)
    term_run(pg, 'echo $?:$PAGER:$GIT_PAGER:$GIT_EDITOR.'); check('no pager and no editor forced on the shell', log(pg)[-2] == '0:::.', log(pg)[-3:])

def vims(pids): return [p for p, v in alive(pids).items() if 'vim' in v]
def life(binary, br, home, how):
    s = start(binary, project({'code.ts': CODE}), cwd=REPO, home=home); pg = page(br, s.url); ready(pg); vim(pg, 'code.ts'); kids = tree(s.p.pid); v = vims(kids)
    if how == 'the tab closed': pg.context.close()
    else: s.p.kill(); s.p.wait(5)
    t = gone_within(v, 6); check(f'{how}: no vim is left', len(v) >= 1 and t is not None, (v, alive(v))); print(f'      {how}: vim {v} gone in {t and round(t, 2)} s')
    if how == 'the tab closed': stop(s)
    left = alive(kids); time.sleep(.5); left = {p: x for p, x in alive(kids).items() if p in left}; check(f'{how}: nor anything else', not left, left); reap(left)

def shots(pg, folder):
    os.makedirs(folder, exist_ok=True); open_file(pg, 'code.ts'); term_run(pg, 'clear'); term_run(pg, 'git log --oneline | head -3; ls'); time.sleep(1.8); pg.screenshot(path=os.path.join(folder, 'vim-before.png'))
    vim(pg, 'code.ts'); keys(pg, ':syntax on\r:set number\r:12\r'); time.sleep(.8); pg.screenshot(path=os.path.join(folder, 'vim.png')); quit_vim(pg); time.sleep(.4)

if __name__ == '__main__':
    binary = build(); home = os.path.join(TMP, 'home'); os.makedirs(home)
    d = project({'code.ts': CODE}, git=True)
    for a in (['config', 'user.name', 't'], ['config', 'user.email', 't@t'], ['config', 'core.editor', VIM]): git(d, *a)
    for i in range(60): git(d, 'commit', '-q', '--allow-empty', '-m', f'commit {i}')
    s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = page(br, s.url); ready(pg); term_ready(pg); open_file(pg, 'code.ts'); time.sleep(.5)
        for f in (lambda: place(pg, s), lambda: moving(pg), lambda: narrow(pg), lambda: looks(pg), lambda: with_git(pg, s)):
            try: f()
            except Exception as e: check('the scenario went to its end', False, repr(e)[:300]); pg.keyboard.press('Control+c'); time.sleep(.5); quit_vim(pg)
        if os.environ.get('SHOT'): shots(pg, os.environ['SHOT'])
        check('no errors on the page', not pg.errs, pg.errs); pg.context.close()
        for how in ('the tab closed', 'kill -9'): life(binary, br, home, how)
    done('term_full')
