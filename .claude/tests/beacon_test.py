# Shared helper for the scenarios in this folder: build the server once, run it on a temporary project,
# drive the page in Chromium (Playwright, sync API), count checks.
#
#   from beacon_test import *
#   binary = build()                                  # once per run, into a temporary folder
#   srv = start(binary, project(git=True))            # srv.url: the printed link; srv.dir is the project
#   (the link's key works once: cookie(url) spends it, keeps the cookie, and page() and raw sockets use that cookie)
#   with browser() as br:
#       pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts'); ...
#   stop(srv); done()
#
# Python with Playwright: PW_PY below, or any python3 that has the package. BEACON_QUIET=1 prints only failures.
import atexit, contextlib, glob, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PW_PY = os.environ.get('BEACON_PW_PY') or os.path.expanduser('~/.claude/projects/' + REPO.replace('/', '-') + '/pwvenv/bin/python')   # a venv kept outside the repository, next to the session files
try:
    from playwright.sync_api import sync_playwright
except ImportError:                                                           # started with a python that has no Playwright: start again with the one that has
    if os.path.exists(PW_PY) and not os.environ.get('BEACON_PW'): os.execve(PW_PY, [PW_PY] + sys.argv, dict(os.environ, BEACON_PW='1'))
    raise
ARGS = ['--mute-audio', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
TMP = tempfile.mkdtemp(prefix='beacon-test-')
HOME_TMP = os.path.join(TMP, 'server-home'); os.makedirs(HOME_TMP)
_n = [0, 0]; _servers = []
# The shell of the terminal reads the rc files and writes the history of this folder, never the owner's; a test with rc files of its own sets ZDOTDIR.
os.environ['ZDOTDIR'] = os.path.join(TMP, 'zsh'); os.makedirs(os.environ['ZDOTDIR']); os.environ.pop('HISTFILE', None)
open(os.path.join(os.environ['ZDOTDIR'], '.zshrc'), 'w').write("PROMPT='%1~ ❯ '\nunsetopt share_history\n")
atexit.register(lambda: ([stop(s) for s in list(_servers)], shutil.rmtree(TMP, ignore_errors=True)))   # also when a scenario dies half-way

def check(name, cond, note=''):
    _n[0 if cond else 1] += 1
    if not cond or not os.environ.get('BEACON_QUIET'): print(('PASS  ' if cond else 'FAIL  ') + name + (('  — ' + str(note)[:160]) if note and not cond else ''))
    return bool(cond)
def done(label=''):
    for s in list(_servers): stop(s)
    print(f"{label + ': ' if label else ''}{_n[0]} passed, {_n[1]} failed"); sys.exit(1 if _n[1] else 0)

# ---- the server ----
def build(src=REPO, name='beacon'):
    out = os.path.join(TMP, 'bin', name); os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(['go', 'build', '-o', out, '.'], cwd=src, check=True)
    for k in ('GOCACHE', 'GOMODCACHE'): os.environ[k] = subprocess.check_output(['go', 'env', k], text=True).strip()   # Live of Go builds in the server's temporary HOME: the caches stay the machine's
    return out
def git_env():
    """The environment for the git a scenario runs itself: neither the owner's ~/.gitconfig nor the machine's, a name and mail of the tests."""
    who = {f'GIT_{w}_{k}': v for w in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 't'), ('EMAIL', 't@t'))}
    return dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', **who)
def project(files=None, git=False):
    d = tempfile.mkdtemp(prefix='proj-', dir=TMP)
    for f, text in (files or {'app.ts': 'const a = 1;\n'}).items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(text)
    if git:
        for c in (['init', '-q', '-b', 'main'], ['add', '-A'], ['commit', '-qm', 'first']): subprocess.run(['git'] + c, cwd=d, check=True, env=git_env())
    return d
def bare_remote(d):
    """A bare repository next to project d, added to it as origin. Its HEAD is main, the branch of project(git=True): git's own default may be
    another name, and then HEAD of the remote is a branch without commits after a good push."""
    r = d + '-remote.git'
    for c in (['init', '-q', '--bare', '-b', 'main', r], ['-C', d, 'remote', 'add', 'origin', r]): subprocess.run(['git'] + c, check=True, env=git_env())
    return r
class Server: pass
def start(binary, folder, cwd=None, home=None):
    """cwd: the repo folder = the page and Live scripts are read from disk (passed to the server as BEACON_DEV; the server never reads
    them from its working folder); anything else or None = the embedded page. home: the server's HOME (and USERPROFILE);
    None = a temporary folder, one for the run. Never the owner's: the server keeps meetings, tasks and the pocket in HOME/.beacon.
    That home has no ~/.gitconfig, so the name and mail for the commits of the server come in its environment (a test's own ones win)."""
    s = Server(); s.dir = folder; s.log = os.path.join(tempfile.mkdtemp(prefix='run-', dir=TMP), 'server.log')
    env = dict(os.environ); env.pop('BEACON_DEV', None)
    env['HOME'] = env['USERPROFILE'] = s.home = home or HOME_TMP
    for who in ('AUTHOR', 'COMMITTER'): env.setdefault(f'GIT_{who}_NAME', 't'); env.setdefault(f'GIT_{who}_EMAIL', 't@t')
    if cwd and os.path.isfile(os.path.join(cwd, 'go.mod')) and os.path.isfile(os.path.join(cwd, 'web', 'index.html')): env['BEACON_DEV'] = os.path.abspath(cwd)
    s.p = subprocess.Popen([binary, '-no-open', '-port', '0', folder], cwd=cwd or os.path.dirname(s.log), stdout=open(s.log, 'w'), stderr=subprocess.STDOUT, env=env)
    for _ in range(200):
        m = re.search(r'open:\s+(http\S+)', open(s.log).read())
        if m: s.url = m.group(1); _servers.append(s); return s
        time.sleep(.05)
    s.p.terminate(); raise SystemExit('server did not start: ' + open(s.log).read()[:300])
class _NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
_cookies = {}
def cookie(url):
    """(name, value) of the cookie that the link's one-time key buys. The key is spent here once per link; every later page or socket
    of the test gets the same cookie."""
    if url not in _cookies:
        try: r = urllib.request.build_opener(_NoRedir).open(url); code, hdr = r.status, r.headers
        except urllib.error.HTTPError as e: code, hdr = e.code, e.headers
        c = (hdr.get('Set-Cookie') or '').split(';')[0]
        if code != 303 or '=' not in c: raise SystemExit(f'the link gave no cookie ({code}): {url}')
        _cookies[url] = tuple(c.split('=', 1))
    return _cookies[url]
def origin(url): return re.match(r'http://[^/]+', url).group(0)
def give(ctx, url):                                                          # the link's cookie into a browser context, with no page
    n, v = cookie(url); ctx.add_cookies([{'name': n, 'value': v, 'url': origin(url) + '/'}])
def stop(s):
    if s in _servers: _servers.remove(s)
    s.p.terminate()                                                           # only the process started here, by its pid
    try: s.p.wait(3)
    except Exception: s.p.kill()

# ---- the browser ----
def _chrome():
    for p in sorted(glob.glob(os.path.expanduser('~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*')), reverse=True): return p
# the page's script is not reachable from a test in every layout, so the test drives keys and the DOM, and holds a WebSocket it can cut
INIT = """(() => { const Real = WebSocket; window.__ws = []; window.__block = false;
  window.WebSocket = class extends Real { constructor(u, ...a) { super(window.__block ? 'ws://127.0.0.1:9/' : u, ...a); window.__ws.push(this); } }; })()"""
@contextlib.contextmanager
def browser():
    with sync_playwright() as pw:
        try: br = pw.chromium.launch(args=ARGS)
        except Exception: br = pw.chromium.launch(executable_path=_chrome(), args=ARGS)
        try: yield br
        finally: br.close()
# «подсветка» turns Live off and its button away (web/js/editor/rail.js): pages of the tests start with it off, unless a test sets HL_OFF = False
# (import beacon_test; beacon_test.HL_OFF = False). Only the first load of a context: a switch made in the test is kept over a reload.
HL_OFF = True
# the menu on the left folds into a star when the mouse is away (web/js/scene/sidemenu.js): pages of the tests keep it unfolded, unless a test sets SIDE_PIN = False
SIDE_PIN = True
def page(br, url, init='', keep=False):
    """A fresh context: nothing kept from other pages, the outside network closed. pg.errs collects console errors and exceptions.
    keep: the settings of the machine (HOME/.beacon/prefs.json) stay; else they go too, or the page would take those of the page before."""
    for s in _servers:
        if not keep and url.startswith(origin(s.url) + '/'):
            with contextlib.suppress(FileNotFoundError): os.remove(os.path.join(s.home, '.beacon', 'prefs.json'))
    hl = ";try { if (localStorage.getItem('beacon-hlfn') === null) localStorage.setItem('beacon-hlfn', '0'); } catch (e) {}" if HL_OFF else ''
    if SIDE_PIN: hl += ";try { if (localStorage.getItem('beacon-sidepin') === null) localStorage.setItem('beacon-sidepin', '1'); } catch (e) {}"
    ctx = br.new_context(viewport={'width': 1440, 'height': 900}); ctx.add_init_script(INIT + hl + ';' + init)
    ctx.route(lambda u: not u.startswith(('http://127.0.0.1', 'file:')), lambda r: r.abort())   # weather, rates and fonts stay unasked
    pg = ctx.new_page(); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append('exception: ' + str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'net::ERR' not in m.text and 'Failed to load resource' not in m.text and pg.errs.append('console: ' + m.text))
    if '?t=' in url:                                                          # a printed link: its cookie, and the page without the key
        give(ctx, url); url = origin(url) + '/'
    pg.goto(url); return pg

G = "(id => document.getElementById(id))"
STATE = "({ses: $('ses').hidden ? '' : $('ses').className, tag: $('tagS').textContent, root: $('rootBtn').textContent, file: $('tagM').textContent, ws: window.__ws && __ws.length ? __ws[__ws.length - 1].readyState : -1, tabs: [...document.querySelectorAll('#tabs .tab[data-i] span')].map(e => e.textContent), text: $('ta').value})".replace("$(", G + "(")
def state(pg): return pg.evaluate(STATE)
def ev(pg, js): return pg.evaluate(js.replace("$(", G + "("))                 # $('id') works in the expression
def wait(pg, cond, what, t=8):
    """cond: a function of state(), or a JS expression (with $('id')) that turns true."""
    end = time.time() + t
    while time.time() < end:
        try:
            if (ev(pg, cond) if isinstance(cond, str) else cond(state(pg))): return True
        except Exception: pass
        time.sleep(.05)
    raise AssertionError('timeout waiting for ' + what)
def waits(pg, cond, what, t=8):                                               # the same, as a value for check()
    try: return wait(pg, cond, what, t)
    except AssertionError: return False
def ready(pg):
    wait(pg, lambda s: s['ses'] == '' and s['ws'] == 1 and s['tag'] not in ('нет связи', ''), 'the page to connect'); time.sleep(.4)
def key(pg, k, pause=.15): pg.keyboard.press(k); time.sleep(pause)
def open_file(pg, name):
    pg.bring_to_front(); key(pg, 'Escape'); key(pg, 'Meta+p'); pg.fill('#palIn', name); time.sleep(.3); key(pg, 'Enter')
    wait(pg, lambda s: s['file'] == name.split('/')[-1] and name.split('/')[-1] in s['tabs'], 'file ' + name)
def type_text(pg, text, replace=True):
    pg.focus('#ta')
    if replace: key(pg, 'Meta+a', .05)
    pg.keyboard.insert_text(text); time.sleep(.2)
def save(pg): pg.focus('#ta'); key(pg, 'Meta+s', .7)
TREE_ON = "RAIL.mm === 1 && RP.shown && !!$('rail') && !!$('rail').closest('#rpLayer') && document.documentElement.classList.contains('rp-show')"
def tree_open(pg): ev(pg, "document.activeElement === ta || ta.focus()"); pg.keyboard.press('Alt+e'); wait(pg, TREE_ON + " && RC.H > 0", 'the tree of functions')   # only when it is closed: Alt+E is the one key that opens and closes it
def text(pg): return pg.evaluate("document.getElementById('ta').value")
def line_classes(pg, n):
    """Classes of line n (from 1) in the painted layer: [line's own, [each span's]]; None when the line is not on screen."""
    return pg.evaluate("n => { const top = document.querySelector('#hl .l'); const lh = top ? top.getBoundingClientRect().height : 0; const all = [...document.querySelectorAll('#hl .l')];"
                       " const first = top ? Math.round((top.offsetTop || 0) / (lh || 1)) : 0; const l = all[n - 1 - first]; return l ? [l.className, [...l.querySelectorAll('span')].map(s => s.className)] : null; }", n)
def cut_socket(pg):
    pg.evaluate("__block = true; __ws[__ws.length - 1].close()"); wait(pg, lambda s: s['tag'] == 'нет связи', 'no connection')
# ---- the terminal, in any mode of the server (BEACON_TERM: not set = the line of zsh itself, shell, line)
def term_ready(pg, t=20):
    """The terminal is open, its shell takes keys and no command runs."""
    wait(pg, "!$('term').hidden && !tm.busy && (tm.zle === false && !!tm.cwd || tm.zle && !tm.hold && !tm.dead)", 'the terminal to be ready', t)
def term_run(pg, cmd, end=True, t=15):
    """Types cmd into the terminal with the keys, Enter, and waits for its end (end=False: for its start). With the line of zsh the end is the
    event of the shell, not the look of the screen: a command may be over before the next question of the test."""
    term_ready(pg)
    ev(pg, "(window.__tmEnds === undefined && (window.__tmEnds = 0, tmEvent = (f => o => { f(o); if (o.k === 'begin') __tmBegun++; if (o.k === 'end' || o.k === 'gone') __tmEnds++; })(tmEvent)), window.__tmBegun = 0, __tmEnds = 0)")
    pg.focus('#tmIn'); pg.keyboard.type(cmd); pg.keyboard.press('Enter')
    if end: wait(pg, "tm.zle ? __tmEnds > 0 && !tm.busy : !tm.busy", 'the end of ' + cmd, t)
    else: wait(pg, "tm.zle ? __tmBegun > 0 : tm.busy", 'the start of ' + cmd, t)
    pg.evaluate("async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); }")   # the view draws once a frame
def term_prompt(pg):
    """The prompt on the screen: that of zsh itself or the page's own."""
    return pg.evaluate("tm.zle ? ([...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent.trimEnd()).filter(Boolean).pop() || '') : $('tmPs').textContent.trimEnd()".replace("$('tmPs')", "document.getElementById('tmPs')"))
# ---- shared by several scenarios
# init for page(): the page sees «reduce motion» from its first script on (pg.emulate_media switches a page that is already open)
STILL = "matchMedia = (m => q => q.includes('reduced-motion') ? Object.assign(new EventTarget(), {matches: true, media: q}) : m(q))(matchMedia.bind(window));"
# init for page(): __ops = the op of every message sent, __sent = [op, src, length of text, length of the message]; `complete` is held back __delay ms
OPS = """(() => { window.__ops = []; window.__sent = []; window.__delay = 0; const s0 = WebSocket.prototype.send;
  WebSocket.prototype.send = function (m) { let op = ''; try { const o = JSON.parse(m); op = o.op; __sent.push([op, o.src || '', (o.text || '').length, m.length]); } catch (e) {} __ops.push(op);
    if (op === 'complete' && __delay) { setTimeout(() => s0.call(this, m), __delay); return; } return s0.call(this, m); }; })()"""
def ops(pg, op): return ev(pg, f"__ops.filter(x => x === '{op}').length")     # how many went (a page opened with OPS)
TS = os.environ.get('BEACON_TEST_TS') or '/Users/evgenijminko/sandbox/saga-playground/node_modules/typescript'
TSCONFIG = '{"compilerOptions":{"strict":true,"module":"esnext","moduleResolution":"bundler","target":"es2020","jsx":"preserve","noEmit":true}}'
def need_ts(label):
    """No TypeScript or no node on this machine: the scenario ends here, skipped, not failed."""
    if not os.path.isfile(os.path.join(TS, 'lib', 'tsserver.js')) or not shutil.which('node'): print(f'{label}: 0 passed, 0 failed (skipped: no typescript)'); sys.exit(0)
def link_ts(d): os.makedirs(os.path.join(d, 'node_modules'), exist_ok=True); os.symlink(TS, os.path.join(d, 'node_modules', 'typescript'))
def resize(pg, w, h):
    """The window becomes w×h and the scene is built anew for it."""
    pg.set_viewport_size({'width': w, 'height': h}); wait(pg, f'innerWidth === {w} && innerHeight === {h} && W === hero.clientWidth && H === hero.clientHeight', 'the rebuild after the resize'); time.sleep(.3)
def select_lines(pg, box, a, b):
    """Selects lines a..b of the code shown in the window box (an id), from the start of a to the end of b; gives the selected text."""
    return ev(pg, f"""(() => {{ const p = $('{box}'), q1 = p.querySelector('.q[data-n="{a}"]'), q2 = p.querySelector('.q[data-n="{b}"]'); if (!q1 || !q2) return '';
      const r = document.createRange(); r.setStart(q1, 0); r.setEnd(q2, q2.childNodes.length); const s = getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString(); }})()""")
def shot(pg, var, name='', **kw):
    """A picture, only when the environment variable var says where: a file, or a folder for name."""
    to = os.environ.get(var)
    if to: time.sleep(.3); pg.screenshot(path=os.path.join(to, name) if name else to, **kw)
LIVE = "(l => l ? {on: !!l.on, busy: !!l.busy, jestBusy: !!l.jestBusy, halted: !!l.halted, items: l.items ? l.items.size : 0} : {on: false, busy: false, jestBusy: false, halted: false, items: 0})(cur && cur.lv)"
def live_state(pg):
    """Live of the open file from cur.lv, not from the button's text: {on, busy, jestBusy, halted, items (lines with notes)}."""
    return pg.evaluate(LIVE)
# draw() of the code wrapped: every call goes to __d, put down to the event that queued it ('now': called at once). FRAMES: n frames, each after a timer
WRAP = """() => { const real = draw, raf = window.requestAnimationFrame; window.__d = []; window.__by = '';
  window.requestAnimationFrame = cb => { if (cb !== window.draw) return raf.call(window, cb);
    const by = window.event ? window.event.type : 'other';
    return raf.call(window, t => { window.__by = by; try { cb(t); } finally { window.__by = ''; } }); };
  window.draw = function () { window.__d.push(window.__by || 'now'); return real(); }; }"""
FRAMES = "async n => { for (let i = 0; i < n; i++) await new Promise(r => setTimeout(() => requestAnimationFrame(() => r()), 0)); }"
def restore_socket(pg):
    pg.evaluate("__block = false"); wait(pg, lambda s: s['ws'] == 1 and s['tag'] != 'нет связи', 'the connection back', 12)   # the page retries by itself every 1.5 s
