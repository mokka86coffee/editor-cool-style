# Камин, часть 14, step 1: the commit window is drawn through a list of looks (cmLooks; CM_LOOK, the first look, is the window as it was).
#   L1 cmLooks and CM_LOOK are there, CM_LOOK is the look when no other one is on
#   L2 in every state of the window its markup, ticks, message, classes and focus are those of commit_looks.json, taken from the code before the
#      looks were split off; so is the chain of states (class, words under the disk, step, note) from the first opening to the last
#   L3 a look put into cmLooks draws the window: rows, count, state with its kind, lines of the console, the cover; a switch in the open window keeps the message and the ticks
#   Only a temporary repository with a bare remote beside it, in a temporary HOME.
#   python3 .claude/tests/commit_looks.py             compare
#   BEACON_RECORD=1 python3 .claude/tests/commit_looks.py   write commit_looks.json anew (only when the look of the window is changed on purpose)
import json
from beacon_test import *

GOLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'commit_looks.json'); REC = bool(os.environ.get('BEACON_RECORD'))
d = project({'one/a.txt': 'one\n', 'b.txt': 'one\n', 'c.txt': 'one\n'}, git=True); bare = bare_remote(d); hooks = os.path.join(d, '.git', 'hooks'); os.makedirs(hooks, exist_ok=True)
def git(*c): return subprocess.run(['git'] + list(c), cwd=d, capture_output=True, text=True, env=git_env()).stdout.strip()
def hook(name, body='', at=hooks):
    p = os.path.join(at, name)
    if not body:
        if os.path.exists(p): os.remove(p)
        return
    os.makedirs(at, exist_ok=True); open(p, 'w').write('#!/bin/sh\n' + body + '\n'); os.chmod(p, 0o755)
def put(name, t): open(os.path.join(d, name), 'a').write(t + '\n')
git('push', '-q', '-u', 'origin', 'main')

# the time and what differs from run to run (hashes, temporary folders) go out of the markup. The clock is looked at only while git works: a try with no
# hooks may be over before its first tick
SNAP = """(() => { const c = cmEl.cloneNode(true); c.querySelector('#cmRun').textContent = /^(hook|save|push)$/.test(cm.phase) && /^\\d+,\\d с$/.test($('cmRun').textContent) ? 'T' : '';
  return { hidden: cmEl.hidden, cls: [...cmEl.classList].sort().join(' '), html: c.innerHTML, ticks: [...cmEl.querySelectorAll('input')].map(b => +b.checked).join(''), msg: cmMsg.value, focus: document.activeElement.id || document.activeElement.tagName }; })()"""
# The end of the post-commit step and "wait" (what it left running) leave the server together, in either order: here "wait" always comes second.
# The end of a hook may be told or not before git itself is over, so it is left out of the chain and looked at apart (STEPS).
TRACE = """(() => { const c0 = onCommit; onCommit = o => o.k === 'wait' ? void setTimeout(() => c0(o), 600) : c0(o); window.__tr = []; let off = false; const say = () => { if (off) return; const s = [[...cmEl.classList].sort().join(' '), $('cmState').textContent, $('cmStep').textContent, $('cmNote').textContent].join(' | '); if (s !== __tr[__tr.length - 1]) __tr.push(s); };
  const s0 = cmState, t0 = cmStep; cmState = (...a) => { s0(...a); say(); }; cmStep = o => { off = !o.on; t0(o); say(); off = false; }; window.__say = () => [[...cmEl.classList].sort().join(' '), $('cmState').textContent, $('cmStep').textContent].join(' | '); })()"""
STEPS = """(() => { const was = cm.phase, o = []; for (const [p, st, armed] of [['hook', 'hook', false], ['hook', 'hook armed', true], ['hook', 'hook', true], ['save', 'save', false], ['ready', 'rdy', false]])
  for (const h of ['pre-commit', 'post-commit']) for (const on of [true, false]) { cm.phase = p; cm.armed = armed; cmState(st, 'words'); cmStep({ hook: h, on, code: 0 }); o.push(__say()); } cm.armed = false; cm.phase = was; cmState('bad', 'x'); return o; })()"""
def norm(s):
    s = re.sub(r'<div class="tl[^"]*">error: there was a problem with the editor[^<]*</div>', '', s)   # git's own word of a stop, in small letters: cmWrite does not know it, and it comes only when git is quick enough to say it
    return re.sub(r'\b[0-9a-f]{7,40}\b', 'HASH', re.sub(r'(/private)?/(var|tmp)/[^\s<"]*?proj-[^\s<"/]*?(?=-remote|[\s<"/])', 'DIR', s))
got = {}
def snap(pg, name, cond='true', t=12):
    ok = waits(pg, cond, name, t) and waits(pg, "!tm.fx.size && !cm.asking && !cm.peeking && !cm.staging && !(cm.old && /^(ready|bad|done|pushfail)$/.test(cm.phase) && !cmEl.hidden)", name + ': at rest', 6); time.sleep(.25)
    s = ev(pg, SNAP); s['html'] = norm(s['html']); got[name] = s
    if not ok: check('reached: ' + name, False, ev(pg, "[cm.phase, $('cmState').textContent, cmOut.textContent]"))
def phase(p): return f"!cmEl.hidden && cm.phase === '{p}'"
def message(pg, t):
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.press('Backspace')
    if t: pg.keyboard.type(t)
def tick(pg, n): ev(pg, "[...$('cmFiles').querySelectorAll('input')].find(b => cmList[+b.dataset.i].path === '%s').click()" % n)
def opened(pg): key(pg, 'Alt+k'); wait(pg, phase('ready'), 'git to wait', 12)
def closed(pg): pg.focus('#cmMsg'); key(pg, 'Escape'); wait(pg, 'cmEl.hidden', 'closed'); time.sleep(.9)
STEP = "$('cmStep').textContent.startsWith('хук %s')"

with browser() as br:
    srv = start(build(), d, cwd=REPO); pg = page(br, srv.url, init=STILL + "localStorage.setItem('beacon-commit-push', '0');"); ready(pg); open_file(pg, 'c.txt'); ev(pg, TRACE)
    snap(pg, 'closed, never opened')
    # the hooks run, then git waits
    hook('pre-commit', 'sleep .5\necho "checks of one/a.txt"\nsleep 2.5'); put('one/a.txt', 'two'); put('b.txt', 'two'); put('n.txt', 'new'); time.sleep(.5); key(pg, 'Alt+k')
    snap(pg, 'hook', STEP % 'pre-commit' + " && cmOut.textContent.includes('checks of')")
    key(pg, 'Meta+Enter'); snap(pg, 'hook, Enter without a message')
    snap(pg, 'ready', phase('ready')); key(pg, 'Meta+Enter'); snap(pg, 'ready, Enter without a message')
    ev(pg, "window.__was = [...$('cmFiles').querySelectorAll('input')].map(b => { const w = b.checked; b.checked = false; return w; })"); key(pg, 'Meta+Enter'); snap(pg, 'ready, Enter with no ticks')
    ev(pg, "[...$('cmFiles').querySelectorAll('input')].forEach((b, i) => { b.checked = __was[i]; })"); tick(pg, 'n.txt'); wait(pg, phase('hook') + ' && ' + STEP % 'pre-commit', 'the start over'); message(pg, 'early\nbody'); key(pg, 'Meta+Enter')
    snap(pg, 'armed, n.txt taken off', "cm.armed && " + STEP % 'pre-commit' + " && cmOut.textContent.includes('checks of')")
    tick(pg, 'b.txt'); tick(pg, 'one/a.txt'); snap(pg, 'nothing ticked', phase('bad') + ' && !cmBusy')
    hook('pre-commit'); pg.click('#cmAll'); snap(pg, 'ready, all ticked', phase('ready')); put('b.txt', 'three'); snap(pg, 'changed again', "$('cmFiles').querySelector('.again')")
    pg.click('#cmStop'); snap(pg, 'stopped', phase('bad'))
    # a commit that fails
    hook('commit-msg', 'sleep 2\necho "subject refused"\nexit 1'); pg.focus('#cmMsg'); key(pg, 'Meta+Enter'); wait(pg, phase('ready'), 'ready'); key(pg, 'Meta+Enter')
    snap(pg, 'save', phase('save') + ' && ' + STEP % 'commit-msg'); snap(pg, 'commit failed', phase('bad')); hook('commit-msg')
    hook('pre-commit', 'echo "one/a.txt:2:1 wrong"\necho "b.txt"\necho "  2:1  error  word"\nsleep .6\nexit 1'); pg.focus('#cmMsg'); key(pg, 'Meta+Enter'); snap(pg, 'checks failed', phase('bad') + " && cmOut.querySelector('.cmLink')")
    # without the checks, then the end
    hook('post-commit', 'sleep 2\necho "after it"\nsleep .5'); ev(pg, "$('cmNoHook').click()"); pg.focus('#cmMsg'); key(pg, 'Meta+Enter'); snap(pg, 'ready, no hooks', phase('ready')); key(pg, 'Meta+Enter')
    snap(pg, 'post-commit', phase('save') + ' && ' + STEP % 'post-commit'); snap(pg, 'done', phase('done')); closed(pg); snap(pg, 'closed after done'); hook('pre-commit')
    hook('post-commit', 'sleep .5\nexit 3'); put('b.txt', 'four'); opened(pg); message(pg, 'post fails'); key(pg, 'Meta+Enter'); snap(pg, 'post-commit failed', phase('done')); key(pg, 'Meta+Enter'); snap(pg, 'post-commit failed, Enter'); closed(pg)
    # what post-commit left running, push, a push that fails, stops, goes
    hook('post-commit', 'sleep .5\nsleep 3 &'); hook('pre-receive', 'sleep 3', os.path.join(bare, 'hooks')); put('b.txt', 'five'); opened(pg); message(pg, 'pushed'); ev(pg, "$('cmPush').checked = true"); key(pg, 'Meta+Enter')
    snap(pg, 'post-commit left running', "$('cmState').textContent === 'хук post-commit ещё работает'"); snap(pg, 'push', phase('push') + " && cmOut.textContent.includes('git push')"); closed(pg); snap(pg, 'closed in push')
    key(pg, 'Alt+k'); snap(pg, 'opened in push', phase('push')); snap(pg, 'pushed', phase('done')); closed(pg); hook('post-commit')
    hook('pre-receive', 'sleep 1\nexit 1', os.path.join(bare, 'hooks')); put('b.txt', 'six'); opened(pg); message(pg, 'not pushed'); key(pg, 'Meta+Enter'); snap(pg, 'push failed', phase('pushfail')); closed(pg)
    key(pg, 'Alt+k'); snap(pg, 'opened after a failed push', phase('pushfail')); hook('pre-receive', 'sleep 4', os.path.join(bare, 'hooks')); pg.click('#cmGo'); wait(pg, phase('push') + " && cm.run", 'push again'); time.sleep(.8); pg.click('#cmStop'); snap(pg, 'push stopped', phase('pushfail'))
    hook('pre-receive', '', os.path.join(bare, 'hooks')); pg.click('#cmGo'); snap(pg, 'pushed again', phase('done')); closed(pg)
    # conflicts, a merge
    open(os.path.join(d, 'bad.txt'), 'w').write('<<<<<<< a\n1\n=======\n2\n>>>>>>> b\n'); time.sleep(.5); key(pg, 'Alt+k'); snap(pg, 'conflict', phase('bad') + " && $('cmNote').querySelector('.cmLink')"); closed(pg); os.remove(os.path.join(d, 'bad.txt')); git('reset', '-q')
    git('checkout', '-qb', 'side'); put('c.txt', 'side'); git('commit', '-qam', 'side'); git('checkout', '-q', 'main'); put('b.txt', 'main'); git('commit', '-qam', 'main'); git('merge', '--no-ff', '--no-commit', 'side')
    ev(pg, 'readBranch()'); wait(pg, "gitOp === 'merge'", 'the merge'); ev(pg, "$('cmPush').checked = false, localStorage.setItem('beacon-commit-push', '0')"); opened(pg); tick(pg, 'c.txt'); snap(pg, 'merge, a tick put back'); message(pg, 'merged'); key(pg, 'Meta+Enter'); snap(pg, 'merge done', phase('done')); closed(pg)
    # a message from a hook; an edit not saved when Enter is pressed
    hook('prepare-commit-msg', 'echo "TASK-1 " > "$1"'); put('b.txt', 'seven'); opened(pg); snap(pg, 'a message from the hook', "cmMsg.value !== ''"); hook('prepare-commit-msg')
    ev(pg, "(ta.value += 'typed\\n', ta.dispatchEvent(new Event('input')), cmPaint())"); message(pg, 'with the edit'); snap(pg, 'ready, an edit not saved'); hook('pre-commit', 'sleep 2'); key(pg, 'Meta+Enter')
    snap(pg, 'started over with the edit', "cm.armed && !order.some(d => d.dirty) && " + STEP % 'pre-commit'); snap(pg, 'done with the edit', phase('done')); closed(pg); hook('pre-commit')
    # cut off; what the server refuses (answers put in by the test)
    ev(pg, "(window.__c0 = call, window.__r0 = repoList, window.__s0 = cmSaveDirty, call = (op, a) => window.__ans && __ans[op] ? __ans[op]() : __c0(op, a), true)")
    put('b.txt', 'eight'); opened(pg); message(pg, 'cut'); ev(pg, "cmHalt('связь прервалась')"); snap(pg, 'cut off, git waiting'); time.sleep(1)
    hook('commit-msg', 'sleep 3'); key(pg, 'Meta+Enter'); wait(pg, phase('ready'), 'ready'); key(pg, 'Meta+Enter'); wait(pg, phase('save') + ' && ' + STEP % 'commit-msg', 'save'); ev(pg, "cmHalt('связь прервалась')"); snap(pg, 'cut off in save', phase('lost')); time.sleep(1); hook('commit-msg')
    ev(pg, "void (window.__ans = { gitlog: async () => ({ head: 'h', commits: [{ h: 'h', s: cm.subj }] }) })"); key(pg, 'Meta+Enter'); snap(pg, 'cut off in save, the commit was made', phase('done')); ev(pg, 'void (__ans = null)'); closed(pg)
    opened(pg); message(pg, 'refused'); ev(pg, "void (window.__ans = { gitmsg: async () => { throw Error('x'); } })"); key(pg, 'Meta+Enter'); snap(pg, 'the message not taken', "$('cmNote').textContent !== ''"); pg.click('#cmStop'); wait(pg, phase('bad'), 'stopped')
    ev(pg, "void (__ans = { gitprep: async () => { throw Error('busy'); } })"); pg.focus('#cmMsg'); key(pg, 'Meta+Enter'); snap(pg, 'git did not start', phase('bad') + " && $('cmState').textContent === 'не запустилось'"); ev(pg, 'void (__ans = null)')
    ev(pg, "(cmSaveDirty = async () => false, cmRetry(false).then(() => { cmSaveDirty = __s0; }))"); snap(pg, 'not saved')
    ev(pg, "(repoList = async () => ({ files: [], branch: 'main', upstream: true }), cmRetry(true))"); snap(pg, 'nothing to commit'); ev(pg, "(repoList = async () => { throw Error('x'); }, cmRetry(true))"); time.sleep(.3)
    ev(pg, 'void (repoList = __r0)'); ev(pg, "dispatchEvent(new Event('focus'))"); snap(pg, 'the list not read'); got['the chain of states'] = [norm(s) for s in ev(pg, '__tr')]; got['hooks start and end'] = ev(pg, STEPS); closed(pg)

    if REC:
        # every piece of markup is kept once: the window is nearly the same in all the states
        parts, at = [], {}
        def cut(h): return [at.setdefault(p, (parts.append(p), len(parts) - 1)[1]) if p not in at else at[p] for p in re.split(r'(?=<(?:div|label|button|textarea)\b)', h)]
        out = {k: dict(v, html=cut(v['html'])) if isinstance(v, dict) else v for k, v in got.items()}
        open(GOLD, 'w', encoding='utf-8').write('{"parts": [\n' + ',\n'.join(json.dumps(p, ensure_ascii=False) for p in parts) + '],\n"states": {\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in out.items()) + '}}\n'); print('written', len(out), os.path.getsize(GOLD)); done('recorded')
    g = json.load(open(GOLD, encoding='utf-8')); gold = {k: dict(v, html=''.join(g['parts'][i] for i in v['html'])) if isinstance(v, dict) else v for k, v in g['states'].items()}
    check('L2 the same states as in the file', list(got) == list(gold), set(got) ^ set(gold))
    for k, v in got.items():
        w = gold.get(k); bad = ''
        if v != w and isinstance(v, dict) and w: bad = next(((f, v[f], w[f]) for f in v if f != 'html' and v[f] != w[f]), None) or next((v['html'][max(0, i - 40):i + 60] + '  WAS  ' + w['html'][max(0, i - 40):i + 60] for i in range(len(v['html'])) if v['html'][:i + 1] != w['html'][:i + 1]), 'shorter')
        elif v != w: bad = [x for x in zip(v, w or []) if x[0] != x[1]][:2] or (len(v), len(w or []))
        check('L2 ' + k, v == w, bad)

    if check('L1 cmLooks is there, CM_LOOK is the look', ev(pg, "typeof cmLooks === 'object' && typeof CM_LOOK === 'object' && cm.look === CM_LOOK"), 'no cmLooks'):
        ev(pg, """(() => { window.__on = true; window.__did = []; const log = (n, ...a) => { __did.push([n, ...a]); };
          cmLooks.push({ ...CM_LOOK, on: () => __on, show: () => log('show'), shut: () => log('shut'), cover: on => log('cover', on), state: (st, text, kind) => { log('state', st, kind); CM_LOOK.state(st, text); cmEl.dataset.t = st + '/' + kind; }, row: (f, i) => `<label><input type="checkbox" data-i="${i}" checked><u>${esc(f.path)}</u></label>`,
            count: (on, n) => { $('cmCount').textContent = 'N' + on + '/' + n; }, say: (t, cls) => '[' + cls + ']' + t, press: () => log('press'), typed: () => log('typed'), empty: () => log('empty'), step: (el, o) => log('step', o.hook, o.on, el ? el.textContent : ''), tail: fresh => log('tail', fresh), plain: true, tall: .1 }); })()""")
        hook('pre-commit', 'echo out\nsleep 1.2'); message_now = 'kept text'; key(pg, 'Alt+k'); wait(pg, "cm.phase === 'ready'", 'ready', 12); message(pg, '')
        key(pg, 'Meta+Enter'); pg.click('#cmStop'); time.sleep(.3); did = ev(pg, '__did'); names = [x[0] for x in did]; c = ev(pg, "({rows: $('cmFiles').querySelectorAll('u').length, n: cmList.length, count: $('cmCount').textContent, t: cmEl.dataset.t, log: cmOut.textContent, phase: cm.phase})")
        check('L3a another look draws: show, cover, rows, count, state, the lines', names[0] == 'show' and ['cover', True] in did and c['rows'] == c['n'] > 0 and c['count'] == f"N{c['n']}/{c['n']}" and c['t'] == 'rdy/' and '[step]▸ хук pre-commit' in c['log'] and '[ok]✔' in c['log'] and '[]out' not in c['log'], (names[:3], c))
        check('L3b its typed, empty, press, step, tail are asked; its "стоп" does not stop git', {'typed', 'empty', 'press', 'tail'} <= set(names) and ['step', 'pre-commit', True, '[step]▸ хук pre-commit'] in did and any(x[:3] == ['step', 'pre-commit', False] and x[3] for x in did) and c['phase'] == 'ready', did[-6:])
        message(pg, message_now); ev(pg, "(__did.length = 0, $('cmFiles').querySelector('input').checked = false, __on = false, cmLookSet())"); c = ev(pg, "({did: __did, look: cm.look === CM_LOOK, u: $('cmFiles').querySelectorAll('u').length, t: [...$('cmFiles').querySelectorAll('input')].map(b => b.checked), msg: cmMsg.value, st: $('cmState').textContent, cls: cmEl.classList.contains('rdy')})")
        check('L3c a switch in the open window: the look before is taken off, the message, the ticks and the state stay', c['did'] == [['shut']] and c['look'] and c['u'] == 0 and c['t'][0] is False and all(c['t'][1:]) and c['msg'] == message_now and c['cls'] and c['st'] == 'сохранить', c)
        ev(pg, "(__did.length = 0, __on = true, cmLookSet())"); c = ev(pg, '__did'); check('L3d and back: show, cover, state', [x[0] for x in c][:3] == ['show', 'cover', 'state'], c)
        ev(pg, "(window.__focus = 0, __did.length = 0, ta.addEventListener('focus', () => { __focus = __did.length; }))"); pg.focus('#cmMsg'); key(pg, 'Escape'); check('L3e closing: the cover is off before the caret goes back to the code', ev(pg, "__focus > 0 && __did[__focus - 1][0] === 'cover' && __did[__focus - 1][1] === false && document.activeElement === ta"), ev(pg, '[__focus, __did]'))
        ev(pg, "__on = false"); wait(pg, "!cmBusy", 'git off'); time.sleep(.8); hook('pre-commit')
        kinds = ev(pg, """(() => { const was = []; cmLooks.length = 0; cmLookSet(); const o = CM_LOOK.state; CM_LOOK.state = (st, t, k) => { was.push(k); o(st, t, k); }; cmEl.hidden = false; cm.phase = 'bad'; cmState('bad', 'x', 'stop'); cmState('bad', 'x'); cmFail('x'); CM_LOOK.state = o; cm.phase = ''; cmEl.hidden = true; return was; })()""")
        check('L3f the kind is given to the look, and a state without one drops the last', kinds == ['stop', '', 'start'], kinds)
    check('no page errors', not pg.errs, pg.errs[:3])
done('commit_looks')
