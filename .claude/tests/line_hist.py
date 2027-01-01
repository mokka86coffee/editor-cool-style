# The history of the selected lines, Alt+H (web/js/tools/line-hist.js): a repository with four commits of one line, the answers come over the live socket.
#   python3 .claude/tests/line_hist.py
import os, re, subprocess, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

def src(line, top='', far='export const k300 = 300;', pad='export const k5 = 5;'):
    L = [f'export const k{i} = {i};' for i in range(1200)]; L[300] = far; L[5] = pad
    return top + '/* начало\n const inComment = 1;\n*/\nconst t = `\n  const inTpl = 2;\n`;\nexport function f(a: number) {\n' + line + '\n  return x;\n}\n' + '\n'.join(L) + '\n'
TOP = 'import a1 from "a";\nimport a2 from "b";\n\n'
V = [src('\tconst x = a + 1;'), src('\tconst x = a + two;'), src('\tconst x = a + two + три;', TOP), src('\tconst x = mul(a + two, три);', TOP, 'export const k300 = far;', '    export const k5 = 5;')]
MSG = ['первый', 'второй', 'третий', 'четвёртый\n\nОписание четвёртого']
proj = project({'app.ts': V[0], 'one.ts': 'const only = 1;\n'})
def git(*c, **env): return subprocess.run(['git', *c], cwd=proj, check=True, env=dict(git_env(), **env), capture_output=True, text=True).stdout
git('init', '-q', '-b', 'main')
for i, v in enumerate(V):
    open(os.path.join(proj, 'app.ts'), 'w', encoding='utf-8').write(v); d = f'2026-0{i + 3}-1{i}T12:00:00'
    git('add', '-A'); git('commit', '-qm', MSG[i], GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d, GIT_AUTHOR_NAME=f'Автор{i + 1}')
LONG = '  const long = [' + ', '.join(f'item{i:03}' for i in range(41)) + ', %s];'; TAIL = [f'export const w{i} = {i};' for i in range(3000)]
W = [['function wide() {', '', LONG[:LONG.index('item014')] + '];', '  let one = 1;', '  let two = 2;', '  return long;', '}'], ['function wide() {', LONG % 'tail', '  let one = 1;', '  let two = 2;', '  return long;', '}'], ['function wide() {', LONG % 'tail', '  let one = 1;', '', '  let two = 2;', '  return long;', '}'], ['function wide() {', LONG % 'last', '  let one = 1;', '', '  let two = 2;', '  return long;', '}', '// ' + 'long ' * 160]]
wide = project({'wide.ts': ''})
subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=wide, check=True, env=git_env())
for i, v in enumerate(W):
    open(os.path.join(wide, 'wide.ts'), 'w', encoding='utf-8').write('\n'.join(v + TAIL) + '\n'); d = f'2026-0{i + 3}-1{i}T12:00:00'
    subprocess.run(['git', 'add', '-A'], cwd=wide, check=True, env=git_env()); subprocess.run(['git', 'commit', '-qm', f'длинная {i + 1}'], cwd=wide, check=True, env=dict(git_env(), GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d))
PAY = [f'const r{i} = {i};' for i in range(70)] + ['function pay(sum: number) {', '  const tax = sum * rate;', '  if (sum < limit) return null;', '  const all = sum + tax;', '  return all;', '}'] + [f'const q{i} = {i};' for i in range(70)]; CUT = PAY.index('  if (sum < limit) return null;')
gone = project({'pay.ts': ''}); subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=gone, check=True, env=git_env())      # the owner's own case: the second commit only took one line away, between the lines selected
for i, v in enumerate([PAY, PAY[:CUT] + PAY[CUT + 1:], [x.replace('return all', 'return round(all)') for x in PAY[:CUT] + PAY[CUT + 1:]]]):
    open(os.path.join(gone, 'pay.ts'), 'w', encoding='utf-8').write('\n'.join(v) + '\n'); d = f'2026-0{i + 3}-1{i}T12:00:00'
    subprocess.run(['git', 'add', '-A'], cwd=gone, check=True, env=git_env()); subprocess.run(['git', 'commit', '-qm', f'оплата {i + 1}'], cwd=gone, check=True, env=dict(git_env(), GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d))
def commit(*ops):                                                             # the answer of linehistat made of steps: n — n lines that stay, ('-', line…), ('+', line…), ('~', old, new); steps that touch are one stretch, the numbers are those of `git diff -U0`
    O, N, H, h, c = [], [], [], None, 0
    for op in ops:
        if isinstance(op, int): L = [f'const s{c + i} = {c + i};' for i in range(op)]; c += op; O += L; N += L; h = None; continue
        if not h: h = [len(O), 0, len(N), 0]; H.append(h)
        for x in (op[1:] if op[0] == '-' else op[1:2] if op[0] == '~' else ()): O.append(x); h[1] += 1
        for x in (op[1:] if op[0] == '+' else op[2:] if op[0] == '~' else ()): N.append(x); h[3] += 1
    H = [[a + (na > 0), na, b + (nb > 0), nb] for a, na, b, nb in H]; return dict(ok=True, old='\n'.join(O) + '\n', new='\n'.join(N) + '\n', h=H, hs=H)
def went(n, w='gone'): return ('-', *[f'  {w}{i}(alpha{i}, beta{i});' for i in range(n)])
HASH = git('log', '--format=%H').split()                                      # the newest first
LINE = V[3].split('\n').index('\tconst x = mul(a + two, три);')               # from 0
FAKE = """window.__call = call; window.__fake = {}; call = (op, a) => __fake[op] ? Promise.resolve(__fake[op](a)) : __call(op, a);
  window.__smoke = []; if (typeof lhSmoke === 'object') for (const k of ['open', 'go', 'close', 'size']) lhSmoke[k] = (...a) => __smoke.push([k, a.pop() || null]); 0"""      # another answer of the server, where a test needs one; the smoke has a test of its own (line_smoke.py), here only what it is told

RECT = "(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => Math.round(v * 10) / 10); })"
def rect(pg, q): return pg.evaluate(f"q => {RECT}(document.querySelector(q))", q)
def txt(pg, i): return ev(pg, f"$('{i}').textContent")
def pick(pg, a, b=None): pg.evaluate("([a, b]) => { ta.focus(); ta.setSelectionRange(starts[a], b + 1 < nLines ? starts[b + 1] - 1 : ta.value.length); reveal(); draw(); }", [a, a if b is None else b])
def opened(pg): return waits(pg, "lhOn && $('lh').classList.contains('on') && !!document.querySelector('.lh-ly')", 'the window', 12)
def closed(pg): return waits(pg, "!lhOn && $('lh').hidden", 'the window to close', 12)
def at(pg, n): return waits(pg, f"$('lhNum').textContent.startsWith('{n} из') && !lhs.want && !lhs.tCap && !lhs.gone && document.querySelectorAll('.lh-ly').length === 1", f'commit {n}', 12)
def over(pg, side, cls='word'):                                               # what stands over each ground of a window that is seen: the signs whose middle is inside it
    return pg.evaluate("""([s, cls]) => { const P = document.querySelector('.lh-ly:not(.lh-out) .lh-pn.' + s), F = P.getBoundingClientRect(), w = document.createTreeWalker(P.querySelector('.lh-code'), 4); let n;
      const B = [...P.querySelectorAll('.lh-bk .' + cls)].map(e => e.getBoundingClientRect()).filter(b => b.bottom > F.top && b.top < F.bottom), out = B.map(() => ''); if (!B.length) return out;
      while ((n = w.nextNode())) for (let i = 0; i < n.length; i++) { if (n.data[i] === '\\n') continue; const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getBoundingClientRect(), x = q.x + q.width / 2, y = q.y + q.height / 2; B.forEach((b, k) => { if (x > b.left && x < b.right && y > b.top && y < b.bottom) out[k] += n.data[i]; }); }
      return out; }""", [side, cls])
def drag(pg, side, k=0):                                                      # over two rows, from the first sign of the one the window stands at
    r = pg.evaluate("""([s, k]) => { const P = lhs.w[s === 'old' ? 0 : lhs.w.length - 1], c = P.sc.getBoundingClientRect(); return [c.left, c.top + (P.at + k + .5) * P.lh, P.lh]; }""", [side, k])
    pg.mouse.move(r[0] + 1, r[1]); time.sleep(.7 if side == 'old' else .1); pg.mouse.down(); pg.mouse.move(r[0] + 60, r[1] + 4, steps=3); pg.mouse.move(r[0] + 420, r[1] + r[2], steps=6); pg.mouse.up(); time.sleep(.1)
    return pg.evaluate("getSelection().toString()")
def still_(pg): waits(pg, '!lhs.roll && lhs.sy === lhs.to', 'the scroll to end', 12)
def looks(pg, qs, want):                                                      # [filter, opacity] of each, when the transitions are over
    js = "JSON.stringify([%s].map(q => { const c = getComputedStyle(document.querySelector(q)); return [c.filter, c.opacity]; }))" % ','.join(f"'{q}'" for q in qs); import json
    return waits(pg, js + " === '" + json.dumps(want, separators=(',', ':')) + "'", 'the look', 8) or print('LOOK', pg.evaluate(js))
def says(pg, word): return waits(pg, f"!!flashMsg && flashMsg[0] === '{word}' && !lhOn", word, 12) or print('SAYS', pg.evaluate('[flashMsg, lhOn, document.activeElement.id, ta.selectionStart]'))
def say(pg): return pg.evaluate("[...document.querySelectorAll('.lh-ly:not(.lh-out) .lh-say')].map(e => e.textContent).join() + (document.querySelector('.lh-pn') ? ' и код' : '')")

binary = build(); srv = start(binary, proj, cwd=REPO); bare = start(binary, project({'a.ts': 'const a = 1;\n'}), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); ready(pg); open_file(pg, 'one.ts'); open_file(pg, 'app.ts'); wait(pg, "typeof cur.head === 'string'", 'the commit')
    check('Alt+H is known to the page', pg.evaluate("typeof lhOpen === 'function'")) or done('line_hist')
    pg.evaluate(FAKE); pick(pg, LINE); sel = pg.evaluate('[ta.selectionStart, ta.selectionEnd]'); key(pg, 'Alt+h')
    check('Alt+H opens it on the newest', opened(pg) and txt(pg, 'lhNum') == '4 из 4', txt(pg, 'lhNum')); time.sleep(.8)
    check('nothing is typed into the code', text(pg) == V[3])
    check('the places of the windows', rect(pg, '.lh-pn.new') == [82, 320, 584, 396] and rect(pg, '.lh-pn.old') == [843, 54, 501, 243], (rect(pg, '.lh-pn.new'), rect(pg, '.lh-pn.old')))
    check('the places of the names', rect(pg, '.lh-tg.now')[:2] == [104, 306] and rect(pg, '.lh-tg.was')[:2] == [865, 40], (rect(pg, '.lh-tg.now'), rect(pg, '.lh-tg.was')))
    check('the letters', pg.evaluate("['new', 'old'].map(s => { const c = getComputedStyle(document.querySelector('.lh-pn.' + s + ' .lh-code')); return c.fontSize + '/' + c.lineHeight + ' ' + c.fontWeight; })") == ['10px/17px 400', '8.5px/14px 400'])
    check('the names with the dates', pg.evaluate("['was', 'now'].map(s => document.querySelector('.lh-tg.' + s).textContent)") == ['было12 мая 2026', 'стало13 июня 2026'])
    check('the bottom', [txt(pg, i) for i in ('lhMsg', 'lhWho', 'lhDes', 'lhHash')] == ['четвёртый', 'Автор4', 'Описание четвёртого', HASH[0][:7]])
    check('the changed words of «стало», a tab before them', over(pg, 'new') == ['mul(', ',', ')'], over(pg, 'new')); check('and of «было»', over(pg, 'old') == ['+'], over(pg, 'old'))
    check('a row with other spaces alone: a faint ground, no word', over(pg, 'new', 'soft') == ['export const k5 = 5;'], over(pg, 'new', 'soft'))
    GROUND = "([s, c]) => { const e = document.querySelector('.lh-ly:not(.lh-out) .lh-pn.' + s + ' .lh-bk .' + c); if (!e) return null; const y = getComputedStyle(e), n = v => v.match(/[\\d.]+/g).map(Number); return { bg: n(y.backgroundColor), line: y.boxShadow === 'none' ? null : n(y.boxShadow.match(/rgba?\\([^)]*\\)/)[0]) }; }"
    def ground(q, side, c): return q.evaluate(GROUND, [side, c])
    amber = lambda v: v[0] > v[1] + 60 and v[1] > v[2] + 60
    def marked(v, hue): return bool(v and v['line']) and hue(v['bg']) and hue(v['line']) and .03 <= v['bg'][3] <= .05 and .4 <= v['line'][3] <= .45
    got = [ground(pg, s, 'word') for s in ('new', 'old')]
    check('changed words are marked amber in both windows: a faint ground and a bright line under', all(marked(v, amber) for v in got), got)
    check('no ground over the whole changed row', pg.evaluate("[...document.querySelectorAll('.lh-pn.new .lh-bk i.word')].every(w => ![...w.parentNode.children].some(e => e.classList.contains('row') && e.style.top === w.style.top))"))
    W = "(() => { const P = document.querySelector('.lh-pn.new'), t = document.createTreeWalker(P.querySelector('.lh-code'), 4); let n; while ((n = t.nextNode())) { const i = n.data.indexOf('mul'); if (i >= 0) { const q = document.createRange(); q.setStart(n, i); q.setEnd(n, i + 3); const a = q.getBoundingClientRect(), b = P.querySelector('.word').getBoundingClientRect(); return [b.left - a.left, b.right - a.right]; } } })()"
    d = pg.evaluate(W); check('the mark stands under the changed signs', -3 <= d[0] <= 0 and 0 <= d[1] <= 10, d)   # «mul(»: one sign more to the right
    v = ground(pg, 'new', 'soft'); r, g_, bl, al = v['bg']; check('other spaces alone: a faint grey-blue, no line', bl > r and abs(g_ - r) < 40 and al <= .04 and v['line'] is None, v)
    green = lambda v: v[1] > v[0] + 60 and v[1] > v[2] + 40
    red = lambda v: v[0] > v[1] + 60 and v[0] > v[2] + 60
    check('the row is at .44 of the window', pg.evaluate("(() => { const P = lhs.w[1], b = P.sc.parentNode.getBoundingClientRect(), r = P.sc.querySelector('.word').getBoundingClientRect(); return Math.abs(r.y + r.height / 2 - b.y - b.height * .44) < 1.5; })()"))
    cls = pg.evaluate("""() => ['inComment', 'inTpl'].map(w => { const t = document.createTreeWalker(document.querySelector('.lh-pn.new .lh-code'), 4); let n; while ((n = t.nextNode())) if (n.data.includes(w)) return n.parentNode.className; })""")
    check('a row inside a comment and inside a template', cls == ['c', 's'], cls)
    check('every row in full light', pg.evaluate("[...document.querySelectorAll('.lh-pn.new, .lh-pn.new .lh-code, .lh-pn.new .lh-code span')].every(e => getComputedStyle(e).opacity === '1')"))
    check('the scene sleeps', waits(pg, '!running', 'the scene to stop', 10) and pg.evaluate("!rnSeen() && !fxFrames() && document.documentElement.classList.contains('lh-open')"))
    sm = pg.evaluate('__smoke'); check('the smoke is told the commit and the places', not sm or len(sm) == 1 and sm[0][0] == 'open' and sm[0][1] == {'i': 0, 'n': 4, 'boxes': [865, 54, 1344, 297, 104, 320, 666, 716]}, sm)
    # another commit
    key(pg, 'ArrowLeft', .05); check('← the older one', at(pg, 3) and txt(pg, 'lhMsg') == 'третий' and txt(pg, 'lhHash') == HASH[1][:7], txt(pg, 'lhMsg')); check('its words', over(pg, 'new') == ['+ три'] and over(pg, 'old') == [], (over(pg, 'new'), over(pg, 'old')))
    check('the other change of the commit is marked too', over(pg, 'new', 'all') == TOP.split('\n')[:3], over(pg, 'new', 'all'))
    v = ground(pg, 'new', 'all'); check('an added row is marked green', marked(v, green), v)
    pg.evaluate("window.__most = 0; window.__mo = new MutationObserver(() => __most = Math.max(__most, document.querySelectorAll('.lh-ly').length)); __mo.observe(document.getElementById('lhStage'), { childList: true })")
    for k in ['ArrowRight', 'ArrowLeft', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowLeft', 'ArrowLeft']: key(pg, k, .04)
    check('the oldest: no «было»', at(pg, 1) and pg.evaluate("!document.querySelector('.lh-pn.old') && !document.querySelector('.lh-tg.was') && !document.querySelector('.lh-bk i') && document.getElementById('lhOld').disabled")); check('two layers at most', pg.evaluate('__most') == 2, pg.evaluate('__most'))
    key(pg, 'Home', .05); check('Home', at(pg, 4)); key(pg, 'End', .05); check('End', at(pg, 1)); key(pg, 'Home', .05); at(pg, 4)
    # the pointer on «было»
    pg.mouse.move(1000, 160); check('the pointer on «было»', looks(pg, ['.lh-pn.old', '.lh-pn.new', '.lh-tg.was', '.lh-tg.now'], [['none', '1'], ['blur(2.2px)', '0.34'], ['none', '1'], ['none', '0.5']]))
    pg.mouse.move(760, 200); check('and off it', looks(pg, ['.lh-pn.old', '.lh-pn.new'], [['blur(1.15px)', '0.7'], ['none', '1']]))
    # the text of the windows
    rows = V[3].split('\n')[LINE:LINE + 2]; got = drag(pg, 'new'); check('two rows of «стало» selected', got == '\n'.join(rows), repr(got))
    key(pg, 'Meta+a'); check('«select all» does nothing', pg.evaluate('getSelection().toString()') == '\n'.join(rows)); check('the window is open', pg.evaluate('lhOn'))
    key(pg, 'Meta+c'); check('and copied', pg.evaluate('navigator.clipboard.readText()') == '\n'.join(rows), pg.evaluate('navigator.clipboard.readText()'))
    got = drag(pg, 'old'); check('two rows of «было»', got == '\n'.join(V[2].split('\n')[LINE:LINE + 2]) and pg.evaluate('lhOn'), repr(got)); key(pg, 'ArrowLeft', .05); check('another commit drops the selection', at(pg, 3) and pg.evaluate('getSelection().toString()') == ''); key(pg, 'Home', .05); at(pg, 4)
    # the bottom: the list, the description, the hash
    LIST = "$('lhLst').classList.contains('lh-open')"; b = rect(pg, '#lhOld'); n = rect(pg, '#lhNum')
    pg.mouse.move(b[0] + 15, b[1] + 15); time.sleep(.2); a1 = ev(pg, LIST); pg.mouse.move(60, b[1] + 15); time.sleep(.2); a2 = ev(pg, LIST); pg.mouse.move(n[0] + 20, n[1] - 8); time.sleep(.2); a3 = ev(pg, LIST)
    check('an arrow and the field beside do not open the list', [a1, a2, a3] == [False] * 3, [a1, a2, a3])
    pg.mouse.move(n[0] + 26, n[1] + 15); time.sleep(.7); check('the digits do', ev(pg, LIST) and ev(pg, "getComputedStyle($('lhStage')).opacity") == '0.12' and ev(pg, "$('lhRows').textContent") == '13 июнчетвёртый12 маятретий11 апрвторой10 марпервый', ev(pg, "$('lhRows').textContent"))
    r = rect(pg, '#lhRows [data-k="2"]'); pg.mouse.move(r[0] + 90, r[1] + 13, steps=8); time.sleep(.5); check('the list stays under the pointer', ev(pg, LIST)); check('no description over it', ev(pg, "getComputedStyle($('lhDes')).opacity") == '0')
    pg.mouse.click(r[0] + 90, r[1] + 13); check('a click in the list', at(pg, 2) and txt(pg, 'lhMsg') == 'второй'); pg.mouse.move(760, 200); time.sleep(.5); check('the list goes', not ev(pg, LIST)); key(pg, 'Home', .05); at(pg, 4)
    m = rect(pg, '#lhMsg'); pg.mouse.move(m[0] + 10, m[1] + 10); time.sleep(.5); check('the description over the title', ev(pg, "getComputedStyle($('lhDes')).opacity") == '1' and not ev(pg, LIST))
    h = rect(pg, '#lhHash'); w = rect(pg, '#lhWho'); check('the hash 22 px after the author', abs(h[0] - w[0] - w[2] - 22) < 1, (h, w)); pg.mouse.click(h[0] + 10, h[1] + 10); time.sleep(.2)
    check('a click copies the whole hash', pg.evaluate('navigator.clipboard.readText()') == HASH[0] and txt(pg, 'lhHash') == 'скопировано'); time.sleep(.4); check('and opens nothing', pg.evaluate('lhOn') and not ev(pg, LIST) and ev(pg, "getComputedStyle($('lhDes')).opacity") == '0'); check('the hash is back', waits(pg, f"$('lhHash').textContent === '{HASH[0][:7]}'", 'the hash', 6))
    # the scroll: by the same number of lines, over the whole file; the size
    Y = "lhs.w.map(P => new DOMMatrix(getComputedStyle(P.sc).transform).f / P.lh)"; y0 = pg.evaluate(Y); key(pg, 'ArrowDown'); still_(pg); y1 = pg.evaluate(Y); check('↓ moves both by 46 px of «стало»', all(abs(a - b - 46 / 17) < .05 for a, b in zip(y0, y1)), (y0, y1))
    pg.mouse.move(300, 500); pg.mouse.wheel(0, 100); time.sleep(.2); still_(pg); y2 = pg.evaluate(Y); check('the wheel too', abs(y1[1] - y2[1] - 100 / 17) < .05 and pg.evaluate('!lhs.roll'), (y1, y2))
    pg.mouse.wheel(0, 300 * 17 - 146); time.sleep(.2); still_(pg); check('a change far away is marked in both', over(pg, 'new') == ['far'] and over(pg, 'old') == ['300'], (over(pg, 'new'), over(pg, 'old')))
    k = pg.evaluate("lhs.w.map(P => [P.code.textContent.split('\\n').length - 1, Math.ceil(P.h / P.lh)])"); check('only the rows seen and the spare ones are on the page', all(a <= b + 120 for a, b in k), k)
    keep = drag(pg, 'new', 300); pg.mouse.wheel(0, 170); time.sleep(.2); still_(pg); check('a selection lives through the scroll', keep and pg.evaluate('getSelection().toString()') == keep, repr(keep))
    pg.mouse.wheel(0, 90000); time.sleep(.2); still_(pg); last = pg.evaluate("lhs.w[1].code.textContent.trimEnd().split('\\n').pop()"); check('down to the last line', last == 'export const k1199 = 1199;' and pg.evaluate("lhs.w[1].sc.parentNode.contains(document.elementFromPoint(300, 480))"), last)
    pg.mouse.click(120, 314); time.sleep(.1); still_(pg); y3 = pg.evaluate(Y); check('a press on «стало» goes back', all(abs(a - b) < .05 for a, b in zip(y0, y3)) and over(pg, 'new') == ['mul(', ',', ')'], (y0, y3))
    SZ = "getComputedStyle(document.querySelector('.lh-pn.new .lh-code')).fontSize"; key(pg, '+'); f1 = pg.evaluate(SZ); key(pg, '-'); f0 = pg.evaluate(SZ); check('+ and −', float(f1[:-2]) > 11 and f0 == '10px', (f1, f0))
    # the keys do not go under it
    WINS = "['cm', 'pal', 'peek', 'term', 'rq', 'gitView', 'wPop'].map(i => $(i).hidden).concat(RAIL.mm)"; was = pg.evaluate(WINS.replace('$(i)', 'document.getElementById(i)'))
    for k in ('Alt+s', 'Meta+f', 'Alt+k', 'Meta+p', 'Meta+z', 'Alt+t', 'x', 'Tab'): key(pg, k, .05)
    check('no key acts under it', pg.evaluate(WINS.replace('$(i)', 'document.getElementById(i)')) == was and text(pg) == V[3] and pg.evaluate('lhOn'))
    key(pg, 'Escape'); check('Esc gives the code back', pg.evaluate("document.activeElement === ta && !lhOn") and pg.evaluate('[ta.selectionStart, ta.selectionEnd]') == sel); check('the scene goes on', waits(pg, 'running', 'the scene', 10)); check('hidden', closed(pg))
    check('closed: no timer, no frame', pg.evaluate("!lhs.want && !lhs.roll && ['tHide', 'tGone', 'tCap', 'tList', 'tHash', 'tSize'].every(t => !lhs[t])"))
    pg.evaluate("ta.focus()"); key(pg, 'Meta+g', .8); tree = pg.evaluate('oc.on'); key(pg, 'Alt+h'); ok = opened(pg); key(pg, 'Escape'); check('from the folder tree: it opens, one Esc closes it, the focus is in the code', tree and ok and closed(pg) and pg.evaluate('document.activeElement === ta'), (tree, ok)); key(pg, 'Escape', .6)
    pick(pg, LINE); key(pg, 'Alt+h'); opened(pg); key(pg, 'Alt+h'); check('Alt+H closes', closed(pg)); key(pg, 'Alt+h'); opened(pg); pg.mouse.click(760, 760); check('a press on an empty place closes', closed(pg) and pg.evaluate('document.activeElement === ta'))
    # right after typing: lines above it, the marks not counted yet (a second after the chord: altEat of typing.js holds back text that comes without a key of its own)
    time.sleep(1.1); pg.evaluate("ta.focus(); ta.setSelectionRange(0, 0)"); pg.keyboard.insert_text('// новая\n// ещё\n'); pick(pg, LINE + 2); pg.keyboard.press('Alt+h'); check('lines typed above do not move the history', opened(pg) and txt(pg, 'lhNum') == '4 из 4' and over(pg, 'new') == ['mul(', ',', ')']); key(pg, 'Escape'); closed(pg)
    pick(pg, 0); key(pg, 'Alt+h'); check('a line not committed', says(pg, 'эти строки ещё не в коммите')); pg.focus('#ta'); key(pg, 'Meta+z', .3); check('the text is back', text(pg) == V[3])
    # other answers
    pg.evaluate("__fake.linehist = () => ({ ok: true, items: [] })"); pick(pg, LINE); key(pg, 'Alt+h'); check('no history', says(pg, 'у этих строк нет истории')); pg.evaluate("delete __fake.linehist")
    for name, fake, word in (('more than 2000 lines are changed', "({ ok: true, old: 'a\\n', new: 'b\\n', h: [[1, 1600, 1, 10]], hs: [[1, 1600, 1, 10], [2000, 401, 500, 1]] })", 'слишком много изменений: больше 2000 строк'), ('a new file of more than 2000 lines', "({ ok: true, new: 'b\\n'.repeat(2001) })", 'слишком много изменений: больше 2000 строк'), ('too large or not text', "({ ok: true, none: true })", 'файл слишком большой или не текст')):
        pg.evaluate("__fake.linehistat = () => (%s)" % fake); key(pg, 'Alt+h'); check(name, opened(pg) and say(pg) == word and txt(pg, 'lhMsg') == 'четвёртый' and pg.evaluate("document.querySelector('.lh-tg.now').textContent") == 'стало13 июня 2026', say(pg)); key(pg, 'Escape'); closed(pg)
    pg.evaluate("delete __fake.linehistat")
    open_file(pg, 'one.ts'); wait(pg, "typeof cur.head === 'string'", 'the commit'); pick(pg, 0); key(pg, 'Alt+h'); check('one commit: no arrows, no list', opened(pg) and ev(pg, "getComputedStyle($('lhLst')).visibility") == 'hidden'); key(pg, 'Escape'); closed(pg)
    # the light themes: the window stays dark, the palette is the dark one
    COL = "() => ['.k', '.s', '.n', '.c'].map(q => getComputedStyle(document.querySelector('.lh-pn.new ' + q)).color).concat(getComputedStyle(document.getElementById('lh')).backgroundColor, getComputedStyle(document.querySelector('.lh-tg.now')).color, getComputedStyle(document.querySelector('.lh-code')).color)"
    open_file(pg, 'app.ts'); wait(pg, "typeof cur.head === 'string'", 'the commit'); bad = []
    for s in (0, 1, 2, 3):
        pg.evaluate("s => setSyn(s)", s); seen = []
        for name in (None, 'пыль', 'закат', 'штукатурка'):
            pg.evaluate("n => setTheme(n ? THEMES.findIndex(t => t.includes(n)) : 0)", name); time.sleep(.5); pick(pg, LINE); key(pg, 'Alt+h'); opened(pg); time.sleep(.2); seen.append(pg.evaluate(COL)); key(pg, 'Escape'); closed(pg)
        bad += [(s, k, [(a, b) for a, b in zip(seen[0], x) if a != b]) for k, x in enumerate(seen) if x != seen[0]]
    check('the light themes: the same colours as on the dark', not bad, bad[:1]); errs = [e for e in pg.errs if 'missing part js/tools/line-' not in e]; check('no errors on the page', not errs, errs)
    # lines longer than the window: another repository, 3000 lines; its commits, the oldest first: no line longer than the window; an empty line goes and the long line grows from 150 signs to 400; an empty line comes; the end of the long line changes and a longer one comes
    p3 = page(br, start(binary, wide, cwd=REPO).url); ready(p3); open_file(p3, 'wide.ts'); wait(p3, "typeof cur.head === 'string'", 'the commit'); p3.evaluate(FAKE); pick(p3, 0, 6); key(p3, 'Alt+h'); check('the long file opens', opened(p3) and txt(p3, 'lhNum') == '4 из 4', txt(p3, 'lhNum')); time.sleep(.8)
    X = "lhs.w.map(P => Math.round(new DOMMatrix(getComputedStyle(P.sc).transform).e))"; GR = "(s, c) => { const P = document.querySelector('.lh-ly:not(.lh-out) .lh-pn.' + s), F = P.getBoundingClientRect(); return [...P.querySelectorAll('.lh-bk .' + c)].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left - F.left - 22), Math.round(F.right - r.right), Math.round(r.width), getComputedStyle(e).backgroundColor]; }); }"
    def grounds(s, c): return p3.evaluate("([s, c]) => (%s)(s, c)" % GR, [s, c])
    g = grounds('new', 'word'); check('a changed word past the right edge is brought into the window, 80 px from the left', len(g) == 1 and 76 <= g[0][0] <= 80 and g[0][1] >= 0 and over(p3, 'new') == ['last'], (g, p3.evaluate(X)))
    tags = [rect(p3, '.lh-tg.now'), rect(p3, '.lh-tg.was'), rect(p3, '.lh-pn.new'), rect(p3, '.lh-pn.old'), rect(p3, '#lhCap')]; p3.mouse.move(760, 330); p3.mouse.wheel(-99999, 0); time.sleep(.2); still_(p3); check('the wheel to the left: back to the start', p3.evaluate(X) == [0, 0], p3.evaluate(X))
    time.sleep(1.5); p3.evaluate("window.__long = []; new PerformanceObserver(l => l.getEntries().forEach(e => __long.push(Math.round(e.duration)))).observe({ entryTypes: ['longtask'] }); window.__blocks = lhs.w.map(P => P.code.firstChild)")
    yy = p3.evaluate(Y); p3.mouse.wheel(300, 40); time.sleep(.2); still_(p3); check('the wheel sideways moves both by the same px, the rows stay', p3.evaluate(X) == [-300, -300] and p3.evaluate(Y) == yy, (p3.evaluate(X), yy, p3.evaluate(Y)))
    check('the names, the frames and the bottom stay', tags == [rect(p3, '.lh-tg.now'), rect(p3, '.lh-tg.was'), rect(p3, '.lh-pn.new'), rect(p3, '.lh-pn.old'), rect(p3, '#lhCap')])
    p3.keyboard.down('Shift'); p3.mouse.wheel(0, 100); p3.keyboard.up('Shift'); time.sleep(.2); still_(p3); check('Shift and the wheel too', p3.evaluate(X) == [-400, -400] and p3.evaluate(Y) == yy, p3.evaluate(X))
    p3.mouse.wheel(40, 100); time.sleep(.2); still_(p3); check('mostly down: only the rows move', p3.evaluate(X) == [-400, -400] and p3.evaluate(Y) != yy, p3.evaluate(X)); key(p3, 'ArrowUp', .05); still_(p3); check('↑ keeps the place sideways', p3.evaluate(X) == [-400, -400], p3.evaluate(X))
    for _ in range(12): p3.mouse.wheel(180, 0); time.sleep(.03); p3.mouse.wheel(-150, 0); time.sleep(.03)
    p3.mouse.wheel(99999, 0); time.sleep(.2); still_(p3); ends = p3.evaluate("lhs.w.map(P => { const r = document.createRange(); r.selectNodeContents(P.code); return Math.round(P.sc.parentNode.getBoundingClientRect().right - r.getBoundingClientRect().right); })"); check('as far as the end of the longest line', all(0 <= v <= 14 for v in ends), ends)
    check('sideways: the blocks are not built anew, no task over 50 ms', p3.evaluate("lhs.w.every((P, k) => P.code.firstChild === __blocks[k])") and p3.evaluate('__long') == [], p3.evaluate('__long'))
    key(p3, 'ArrowLeft', .05); check('another commit: back to the start', at(p3, 3) and p3.evaluate(X) == [0, 0], p3.evaluate(X)); time.sleep(.8); g = grounds('new', 'all'); check('an empty line that came has a ground', len(g) == 1 and g[0][2] >= 12 and g[0][3] == 'rgba(127, 227, 164, 0.04)', g)
    key(p3, 'ArrowLeft', .05); at(p3, 2); time.sleep(.8); g = grounds('old', 'all'); check('and one that went', len(g) == 1 and g[0][2] >= 10, g); check('a change that is seen: no shift', p3.evaluate(X) == [0, 0], p3.evaluate(X)); v = ground(p3, 'old', 'all'); check('a deleted row is marked red', marked(v, red), v)
    p3.mouse.wheel(300, 0); time.sleep(.2); still_(p3); check('a window with nothing to the right stands', p3.evaluate(X) == [0, -300], p3.evaluate(X)); key(p3, 'Escape'); closed(p3); check('no errors there', not p3.errs, p3.errs)
    p2 = page(br, bare.url); ready(p2); open_file(p2, 'a.ts'); pick(p2, 0); key(p2, 'Alt+h'); check('a folder without git', says(p2, 'у этой папки нет git'))
    # lines that went, seen in «стало»: a repository where a commit only took one line away
    pg = page(br, start(binary, gone, cwd=REPO).url); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); ready(pg); open_file(pg, 'pay.ts'); wait(pg, "typeof cur.head === 'string'", 'the commit'); pg.evaluate(FAKE); pick(pg, CUT - 2, CUT + 2); key(pg, 'Alt+h')
    check('the commit that only took a line away is in the history', opened(pg) and txt(pg, 'lhNum') == '3 из 3' and 'оплата 2' in ev(pg, "$('lhRows').textContent"), txt(pg, 'lhNum')); key(pg, 'ArrowLeft', .05); at(pg, 2); time.sleep(.8)
    MARKS = """s => { const P = document.querySelector('.lh-ly:not(.lh-out) .lh-pn.' + (s || 'new')), W = lhs.w[s === 'old' ? 0 : lhs.w.length - 1], t = P.querySelector('.lh-sc').getBoundingClientRect().top; return [...P.querySelectorAll('.cut')].map(e => { const r = e.getBoundingClientRect(); return [Math.round((r.top + 1 - t) / W.lh * 100) / 100, Math.round(r.height), Math.round(r.width / W.cw), Math.round((r.left - P.getBoundingClientRect().left - 22) / W.cw)]; }); }"""
    def marks(q=None): return pg.evaluate(MARKS, q)
    check('it stands at that place, a red mark between the rows', txt(pg, 'lhMsg') == 'оплата 2' and marks() == [[CUT, 2, 6, 2]] and abs(pg.evaluate('lhs.w[1].at') - CUT) <= 1, (marks(), CUT)); check('no mark in «было»: there the line itself is red', marks('old') == [] and over(pg, 'old', 'all') == [PAY[CUT].strip()], marks('old'))
    c = pg.evaluate("(() => { const e = document.querySelector('.lh-pn.new .cut'); return e && getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).map(Number); })()"); check('the mark is red', bool(c) and red(c) and .4 <= c[3] <= .45, c)
    def show(ans, n=0):                                                       # the same window on another answer of the server, its first lines selected
        pg.evaluate("a => { __fake.linehistat = () => a; lhs.got.clear(); lhs.drawn = null; const c = lhs.L[lhs.i]; c.n = [1, 1]; c.o = [1, 1]; }", ans); pg.mouse.move(760, 30); pg.evaluate("lhGet(lhs.i).then(t => lhDraw(t, true))"); time.sleep(.15)
        if n: pg.evaluate("n => lhRoll(n * lhs.w[lhs.w.length - 1].lh)", n); time.sleep(.1); still_(pg)
    show(commit(went(1), 20, went(2), 20, ('~', 'call(one, two);', 'call(one, three);'), went(1), ('+', 'let fresh = made;'), 30, went(3)), 30); got = marks()
    check('a mark at a removal at the start, in the middle, on the edge of a block, in a mixed stretch and at the end', [m[0] for m in got] == [0, 20, 41, 72], got)
    show(commit(40, went(1), 10), 20); check('on the edge of two blocks: one mark', [m[0] for m in marks()] == [40], marks())
    a = commit(5, ('~', 'call(one, two);', 'call(one, three);'), 5); show(a); check('a changed line has no mark of a removal', marks() == [], marks()); a = commit(5, ('~', 'call(one);', '  call(one);'), 5); a['h'] = []; show(a); check('nor has one with other spaces alone', marks() == [] and over(pg, 'new', 'soft') == ['call(one);'], marks())
    for name, o, n, side in (('became empty', 'call(one);', '', 'new'), ('was empty', '', 'call(one);', 'old')):
        show(commit(3, ('~', o, n), 5)); v = pg.evaluate("s => [...document.querySelectorAll('.lh-pn.' + s + ' .lh-bk i')].map(e => [e.className, Math.round((e.offsetWidth - 4) / lhs.w[s === 'old' ? 0 : 1].cw), e.offsetLeft])", side); w = ground(pg, side, 'row'); check(f'a changed line that {name}: a short amber mark', v == [['row', 2, -2]] and marked(w, amber), (v, w))
    show(commit(20, went(2), 20), 20); new = commit(20, went(2), 20)['new'].split('\n'); v = pg.evaluate("""() => { const P = lhs.w[1], c = P.sc.getBoundingClientRect(), t = document.createTreeWalker(P.code, 4), out = []; let n, r = 0; while ((n = t.nextNode())) for (let i = 0; i < n.length; i++) if (n.data[i] === '\\n') r++; else if (!i || n.data[i - 1] === '\\n') { const q = document.createRange(); q.setStart(n, i); q.setEnd(n, i + 1); const b = q.getBoundingClientRect(); out.push(Math.round(((b.top + b.bottom) / 2 - c.top) / P.lh - .5 - r)); } return out; }""")
    check('the rows stand where they stood', len(v) > 30 and set(v) == {0}, v[:50]); got = drag(pg, 'new', 19); check('a selection over the place of a removal is the lines themselves', got == '\n'.join(new[19:21]), repr(got)); pg.evaluate('getSelection().removeAllRanges()')
    show(commit(('-', 'first();'), 10, ('+', *['let fresh = made;'] * 50), 10, ('~', 'call(one, two);', 'call(one, three);'), went(2), 10)); M = "([old, r]) => { const S = lhs.w[0].S, m = lhMate(S, old, r), q = {}; if ('row' in m) q.row = m.row; else q.at = m.at; if (m.cut) q.cut = [m.cut.at, m.cut.o, m.cut.n]; return q; }"
    want = [(False, 0, {'row': 1}), (False, 12, {'at': 11}), (False, 59, {'at': 11}), (False, 65, {'row': 16}), (True, 16, {'row': 65}), (False, 70, {'row': 21}), (True, 0, {'at': 0, 'cut': [0, 0, 1]}), (True, 21, {'row': 70}), (True, 23, {'at': 71, 'cut': [71, 22, 2]}), (True, 33, {'row': 80}), (False, 80, {'row': 33})]; got = [pg.evaluate("typeof lhMate === 'function'") and pg.evaluate(M, [o, r]) for o, r, _ in want]; check('the place of a line on the other side', got == [w for *_, w in want], got)
    # the line under the pointer and its place in the other window
    EYE = """() => { const e = document.querySelector('.lh-ly:not(.lh-out) .lh-eye.lh-on'), h = document.querySelectorAll('.lh-ly:not(.lh-out) .lh-hole'); if (!e) return h.length ? 'a hole alone' : null; const E = e.getBoundingClientRect(), s = Math.abs(E.left - lhs.w[0].x + 22) < 2 ? 0 : 1, Q = lhs.w[s], t = Q.sc.getBoundingClientRect().top, rows = [], pos = [], red = [], full = [];
      for (const p of e.querySelectorAll('.lh-pt')) { const L = p.querySelector('.lh-code').textContent.split('\\n').slice(0, -1), y = (p.getBoundingClientRect().top - t) / Q.lh; L.forEach((x, i) => { rows.push(x); pos.push(Math.round((y + i) * 20) / 20); if (getComputedStyle(p).opacity === '1') full.push(x); if (p.classList.contains('lh-red')) red.push(x); }); }
      const m = k => parseFloat(Q.el.style.getPropertyValue(k)), b = Q.el.getBoundingClientRect().top; return { side: s ? 'new' : 'old', rows, pos, red, full, hole: h.length === 1 && h[0] === Q.el ? [m('--e0'), m('--e1')].map(v => Math.round((v + b - t) / Q.lh * 20) / 20) : null, seen: rows.length ? [Math.min(...pos) * Q.lh + t - b, (Math.max(...pos) + 1) * Q.lh + t - b].map(Math.round).concat(Q.h) : [] }; }"""
    def eye(): return pg.evaluate(EYE)
    def point(side, r, f=.5, wait=.25, steps=1):                              # the pointer on a row of a window, f: how far down the row
        q = pg.evaluate("([s, r]) => { const P = lhs.w[s === 'old' ? 0 : 1]; return [P.x + 60, P.sc.getBoundingClientRect().top + r * P.lh, P.lh]; }", [side, r]); pg.mouse.move(q[0], q[1] + f * q[2], steps=steps); time.sleep(wait); still_(pg); settle() if wait >= .2 else None
    def settle(): waits(pg, '!lhs.roll && !lhs.tEye && !(lhs.el && lhs.el.getAnimations({ subtree: true }).length)', 'the other window to stand', 12)
    def quiet(): return pg.evaluate("!lhs.roll && !lhs.tEye")
    def tops(): return pg.evaluate("lhs.w.map(P => Math.round(P.sc.getBoundingClientRect().top))")
    a = commit(10, ('+', *['let fresh = made;'] * 3), 10, ('~', 'call(one, two);', 'call(one, three);'), 10, went(1), 10); A = a['old'].split('\n')[:-1]; B = a['new'].split('\n')[:-1]
    show(a, 10); point('new', 4); e = eye(); check('a line: the same one in «было» with two on each side, the line itself in full light', e and e['side'] == 'old' and e['rows'] == A[2:7] and e['pos'] == [2, 3, 4, 5, 6] and e['hole'] == [2, 7] and e['full'] == [A[4]], e)
    point('new', 15); e = eye(); check('after an insertion: the same line, not the same number', e and e['rows'] == A[10:15] and e['full'] == [B[15]], e)
    point('new', 11); e = eye(); check('an added line: two above its place and two below, none marked', e and e['rows'] == A[8:12] and e['full'] == [] and e['hole'] == [8, 12] and not pg.evaluate("document.querySelector('.lh-eye .lh-bk i')"), e)
    n = pg.evaluate("window.__n = document.querySelector('.lh-eye .lh-sc'); 0"); point('new', 12); check('over the lines of one insertion nothing is built anew', pg.evaluate("__n === document.querySelector('.lh-eye .lh-sc')"))
    point('new', 23); e = eye(); check('a changed line: its pair, with its mark', e and e['full'] == ['call(one, two);'] and pg.evaluate("[...document.querySelectorAll('.lh-eye .lh-me .word')].length") == 1, e)
    point('old', 20); e = eye(); check('and back, from «было»', e and e['side'] == 'new' and e['full'] == ['call(one, three);'] and e['rows'] == B[21:26] and e['hole'] == [21, 26], e)
    show(a, 25); point('new', 34, 0.02); e = eye(); check('the mark of a removal: the line that went, red, in «было»', e and e['side'] == 'old' and e['full'] == [went(1)[1]] and e['rows'] == A[29:34], e); v = pg.evaluate("(() => { const e = document.querySelector('.lh-eye .lh-me .all'); return e && getComputedStyle(e).getPropertyValue('--c'); })()"); check('with the red mark', bool(v) and v.strip() == '255,122,112', v)
    show(a); point('new', 0); e = eye(); check('the first line', e and e['rows'] == A[:3] and e['full'] == A[:1], e); show(a, 40); point('new', len(B) - 1); e = eye(); check('the last line', e and e['rows'] == A[-3:] and e['full'] == A[-1:], e)
    check('the pointer stands: no frame, no timer', quiet()); pg.mouse.move(760, 200); waits(pg, '!lhs.eye', 'the layer to go', 12); check('off the windows: no layer, no gap', eye() is None and quiet(), eye())
    # a place out of sight; nothing under the pointer moves
    b = commit(10, ('+', *['let fresh = made;'] * 50), 60); A = b['old'].split('\n')[:-1]; B = b['new'].split('\n')[:-1]
    show(b, 70); t0 = tops(); point('new', 70, wait=0); pg.mouse.move(300, 700); time.sleep(.5); still_(pg); settle(); t1 = tops(); e = eye(); check('a place out of sight: the other window comes to it, the one under the pointer stands', t1[1] == t0[1] and t1[0] != t0[0] and e and e['seen'][0] >= 0 and e['seen'][1] <= e['seen'][2] and len(e['rows']) == 5 and len(e['full']) == 1 and quiet(), (t0, t1, e))
    d = pg.evaluate('lhs.w[0].dt || 0'); settle(); d = pg.evaluate('lhs.w[0].dt || 0'); pg.mouse.move(760, 30); waits(pg, '!lhs.eye', 'the layer to go', 12); check('off it: it stays there', pg.evaluate('[lhs.w[0].d, lhs.w[0].dt]') == [d, d] and eye() is None)
    show(b, 70); q = pg.evaluate("[lhs.w[1].x + 60, lhs.w[1].y]"); v = pg.evaluate("""([x, y]) => new Promise(done => { let k = 0; const s = document.getElementById('lhStage'), f = () => { const q = lhs.w[1]; if (k++ < 20) { q.el.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: x, clientY: y + 20 + k * 17 })); setTimeout(f, 30); } else done([lhs.w[0].dt, !!lhs.eye]); }; f(); })""", q); check('a pass over twenty rows does not move it', v[0] == 0 and v[1], v)
    show(b, 70); point('new', 70); pg.mouse.click(120, 314); time.sleep(.2); still_(pg); check('a press on «стало» brings both back', pg.evaluate('lhs.w.map(P => P.d).concat(lhs.sy)') == [0, 0, 0], pg.evaluate('lhs.w.map(P => P.d).concat(lhs.sy)'))
    # the scroll, a selection, and everything that ends it
    show(a, 10); point('new', 15); pg.evaluate("window.__off = 0; window.__mo2 = new MutationObserver(() => { if (lhs.roll && document.querySelector('.lh-eye')) __off++; }); __mo2.observe(lhs.ly, { childList: true, subtree: true, attributes: true, attributeFilter: ['style'] })"); pg.mouse.wheel(0, 34); time.sleep(.2); still_(pg); time.sleep(.1); e = eye(); check('the scroll: no layer while it goes, then the line that came under the pointer', pg.evaluate('__off') == 0 and e and e['full'] == [B2 for B2 in a['new'].split('\n')[17:18]], (pg.evaluate('__off'), e))
    show(b, 70); got = drag(pg, 'new', 70); still_(pg); time.sleep(.3); t0 = tops(); pg.mouse.move(300, 690); time.sleep(.4); check('with a selection the place is shown, nothing moves, the selection lives', got and pg.evaluate('getSelection().toString()') == got and tops() == t0 and eye() is not None, (got, t0, tops())); pg.evaluate('getSelection().removeAllRanges()')
    GONE = "!document.querySelector('.lh-ly:not(.lh-out) .lh-on') && !document.querySelector('.lh-hole') && !lhs.tEye && !lhs.eye"
    show(a, 10); point('new', 15); key(pg, '+', .05); check('another size: no layer', pg.evaluate(GONE)); key(pg, '-', .05)
    show(b, 70); point('new', 70, wait=0); key(pg, 'ArrowRight', .05); at(pg, 3); check('another commit in the middle of it: no layer', pg.evaluate(GONE) and pg.evaluate('!lhs.roll && lhs.w.every(P => !P.d && !P.dt)')); key(pg, 'ArrowLeft', .05); at(pg, 2)
    for name, ans in (('a file that came', dict(ok=True, new='a\nb\n')), ('no text', dict(ok=True, none=True)), ('too many changes', dict(ok=True, old='a\n', new='b\n', h=[[1, 2001, 1, 1]], hs=[[1, 2001, 1, 1]]))): show(ans); pg.mouse.move(200, 500); pg.mouse.move(1000, 200); time.sleep(.15); check(name + ': nothing to show, no errors', eye() is None and not pg.errs, pg.errs)
    show(dict(ok=True, old=a['old'], new=a['old'], h=[], hs=[])); point('new', 1); e = eye(); check('a commit with no change: line to line', e and len(e['rows']) == 4, e)
    # a removed line under the pointer in «было»: «стало» moves apart and shows it
    SHIFT = """() => { const P = lhs.w[1]; return [P.code, P.bk].map(s => [...s.querySelectorAll('[data-r]')].map(e => [+e.dataset.r, Math.round((parseFloat(e.style.top) || 0) / P.lh * 100) / 100]).filter(v => v[1])); }"""
    def shift(): return pg.evaluate(SHIFT)
    for n in (1, 5, 11, 12, 300):
        c = commit(20, went(n), 20); B = c['new'].split('\n'); show(c, 20); point('old', 20, wait=.45); e = eye(); k, more = (n, []) if n <= 11 else (9, [f'  ещё {n - 9} удалено']); K = k + len(more)
        check(f'{n} removed: the code of «стало» moves apart, they stand there', e and e['side'] == 'new' and e['rows'] == B[18:20] + list(went(n)[1:k + 1]) + more + B[20:22] and e['pos'] == [18 + i for i in range(K + 4)] and e['red'] == list(went(n)[1:k + 1]) + more and e['hole'] == [18, 22 + K], e)
        v = shift(); check(f'{n}: the code under it goes down by as many rows', v == [[[20, K]], [[20, K]]] and quiet(), v)
    v = pg.evaluate("[...document.querySelectorAll('.lh-eye .lh-red .lh-bk i')].map(e => [e.className, getComputedStyle(e).getPropertyValue('--c').trim()])"); check('red as in «было»', len(v) == 9 and all(x == ['all', '255,122,112'] for x in v), v); check('no mark where it is open', pg.evaluate("!document.querySelector('.lh-eye .cut')"))
    show(commit(20, went(5), 20), 20); point('old', 20, wait=.45); pg.evaluate("window.__n = [document.querySelector('.lh-eye .lh-sc'), lhs.w[1].code.firstChild.firstChild]; 0"); point('old', 23); check('over the other lines of one removal nothing changes', pg.evaluate("__n[0] === document.querySelector('.lh-eye .lh-sc') && __n[1] === lhs.w[1].code.firstChild.firstChild") and shift() == [[[20, 5]], [[20, 5]]], shift())
    point('old', 26); check('off it: the code is back', shift() == [[], []] and eye()['red'] == [], shift())
    show(commit(20, went(5), 20), 20); point('new', 20, .02, wait=.45); e = eye(); check('the mark in «стало» moves nothing', e and e['side'] == 'old' and e['full'] == list(went(5)[1:]) and shift() == [[], []], (e, shift()))
    for name, c, at_, scroll in (('at the start', commit(went(2), 20), 0, 0), ('at the end', commit(20, went(2)), 20, 19)):
        show(c, scroll); point('old', at_, wait=.45); e = eye(); check('removed ' + name, e and e['red'] == list(went(2)[1:]) and len(e['rows']) == 4 and e['pos'][0] == max(0, at_ - 2), e)
    c = commit(5, ('~', 'call(one, two);', 'call(one, three);'), went(1), ('+', 'let fresh = made;'), 30); show(c, 5); point('old', 6, wait=.45); e = eye(); check('removed inside a mixed stretch', e and e['rows'][2:4] == ['  gone0(alpha0, beta0);', 'let fresh = made;'] and e['red'] == ['  gone0(alpha0, beta0);'], e)
    c = commit(20, went(2), 20); show(c, 20); got = drag(pg, 'new', 19); point('old', 20, wait=.45); key(pg, 'Meta+c'); check('a selection in «стало» lives through it, a copy has no removed line', shift() == [[[20, 2]], [[20, 2]]] and got == '\n'.join(c['new'].split('\n')[19:21]) == pg.evaluate('getSelection().toString()') == pg.evaluate('navigator.clipboard.readText()'), (got, pg.evaluate('navigator.clipboard.readText()'))); pg.evaluate('getSelection().removeAllRanges()')
    c = commit(('+', *['let fresh = made;'] * 60), 30, went(3), 20); show(c, 30); point('old', 30, wait=.5); still_(pg); time.sleep(.3); e = eye(); check('a removal out of sight: the window comes to it, then moves apart', e and e['red'] == list(went(3)[1:]) and e['seen'][0] >= 0 and e['seen'][1] <= e['seen'][2] and quiet(), e)
    pg.mouse.wheel(0, 34); time.sleep(.02); v = pg.evaluate("[!!lhs.roll, !document.querySelector('.lh-eye')]"); w = shift(); still_(pg); check('the scroll puts it back', v == [True, True] and w == [[], []], (v, w))
    show(commit(20, went(2), 20), 20); point('old', 20, wait=.15); key(pg, 'ArrowRight', .05); at(pg, 3); check('another commit in the middle of it', pg.evaluate(GONE) and shift() == [[], []]); key(pg, 'ArrowLeft', .05); at(pg, 2)
    show(commit(20, went(5), 20), 20); point('old', 20, wait=.45); pg.mouse.move(760, 200); v = pg.evaluate("document.querySelectorAll('.lh-ly:not(.lh-out) .lh-red').length"); check('off a removed line to no line: the red ones and the moved ones go at once with the code coming back', v == 0 and shift() == [[], []] and eye() is None, (v, shift()))
    show(a, 10); point('new', 4); pg.mouse.move(760, 200); check('a layer with nothing moved apart still fades', pg.evaluate("!!lhs.el && lhs.el.isConnected && !lhs.el.classList.contains('lh-on')"))
    show(commit(15, ('+', *['let fresh = made;'] * 18), 5, went(12), 2), 10); pg.mouse.move(760, 200); pg.mouse.wheel(0, pg.evaluate('25 * lhs.w[1].lh')); still_(pg); point('old', 28, wait=.45); still_(pg); settle(); d, e = pg.evaluate('lhs.w[1].dt'), eye(); t0 = tops(); pg.mouse.wheel(0, 2); time.sleep(.05); still_(pg); t1 = tops(); check('the window has come past the end of the file: the wheel goes on from where the code stands', d > 0 and e and e['red'] and t1[0] <= t0[0], (d, e and len(e['red']), t0, t1))
    pg.set_viewport_size({'width': 1440, 'height': 1100}); time.sleep(.5); show(commit(20, went(12), 20), 20); point('old', 20, wait=.45); e = eye(); check('a higher window takes all twelve', e and e['red'] == list(went(12)[1:]), e); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.5)
    # the same text broken into other lines: the words are matched through the whole stretch
    TINT = """s => { const P = lhs.w[s === 'old' ? 0 : 1], L = P.side.L, q = {}; for (const e of P.bk.querySelectorAll('i:not(.cut)')) { const r = Math.round((parseFloat(e.style.top) - 1) / P.lh), a = Math.round((parseFloat(e.style.left) + 2) / P.cw), n = Math.round((parseFloat(e.style.width) - 4) / P.cw); (q[r] = q[r] || []).push(e.className + ':' + L[r].slice(a, a + n)); } return Object.entries(q).map(([r, v]) => [+r, ...v]); }"""
    def tint(side): return pg.evaluate(TINT, side)
    def soft(n, *L): return [[n + i, 'soft:' + x.strip()] for i, x in enumerate(L) if x.strip()]
    def flow(k=0): return pg.evaluate("k => !!lhPaired(lhs.w[0].S, lhs.w[0].S.H[k]).flow", k)
    def turn(o, n): return commit(5, ('-', *o), ('+', *n), 8)
    ONE = '  const { alpha, beta, gamma, delta, omega } = props;'; MANY = ['  const {', '    alpha,', '    beta,', '    gamma,', '    delta,', '    fresh,', '    omega,', '    extra,', '  } = props;']
    def spread(n, at_): return [[5 + i, ('all:' if i in at_ else 'soft:') + x.strip()] for i, x in enumerate(n)]
    c = turn([ONE], MANY); show(c, 5); got = (tint('new'), tint('old'), marks()); check('one line broken into nine, two items added: only these two are green, the rest faint, nothing red, no mark of a removal', got == (spread(MANY, (5, 7)), soft(5, ONE), []), got)
    for r in (7, 10, 12): point('new', r); e = eye(); check(f'the pointer on new line {r}: the old one in «было»', e and e['side'] == 'old' and e['full'] == [ONE], e)
    point('new', 6); pg.evaluate("window.__n = document.querySelector('.lh-eye .lh-sc'); 0"); point('new', 13); check('over the nine lines nothing is built anew', pg.evaluate("__n === document.querySelector('.lh-eye .lh-sc')"))
    point('old', 5); e = eye(); check('the pointer on the old line: all the new ones, nothing red, the code is not moved apart', e and e['side'] == 'new' and e['full'] == MANY and e['red'] == [] and shift() == [[], []] and e['pos'] == list(range(3, 16)), e)
    got = drag(pg, 'new', 6); check('a copy of the lines broken is the lines themselves', got and got in c['new'], repr(got)); pg.evaluate('getSelection().removeAllRanges()')
    SHORT = ['{', '  a,', '  b,', '  c,', '  d,', '},']; show(turn(['{ a, b, c },'], SHORT), 5); got = (tint('new'), tint('old'), marks()); check('a short list too', got == (spread(SHORT, (4,)), soft(5, '{ a, b, c },'), []), got)
    LIST = [f'item{i:03}' for i in range(40)]; long_ = '  import { ' + ', '.join(LIST) + " } from 'lib';"; n = ['  import {'] + [f'    {x},' for x in LIST[:20]] + ['    fresh1,', '    fresh2,'] + [f'    {x},' for x in LIST[20:]] + ["  } from 'lib';"]
    show(turn([long_], n), 3); got = (tint('new'), tint('old'), marks()); check('a line of 400 signs', len(long_) > 300 and got == (spread(n, (21, 22))[:len(got[0])], soft(5, long_), []) and len(got[0]) > 22, got); point('old', 5); e = eye(); check('not all of them go into the window: the first ones, as many as there is room for', e and e['full'] == n[:pg.evaluate('lhMost(lhs.w[1])')], e)
    o = ['  {', '    a,', '    x,', '    b,', '  },']; n = ['  { a, b },']; show(turn(o, n), 3); got = (tint('new'), tint('old'), marks()); check('five lines made one, an item taken away: only it is red, no mark', got == (soft(5, *n), spread(o, (2,)), []), got)
    point('old', 7); e = eye(); check('the pointer on the item taken away: the new line, not moved apart', e and e['full'] == n and e['red'] == [] and shift() == [[], []], e); point('new', 5); e = eye(); check('on the new line: the five old ones', e and e['side'] == 'old' and e['full'] == o, e)
    show(turn(['  x = [],'], ['  x = [', '    a,', '  ],']), 3); got = (flow(), tint('new'), tint('old'), marks()); check('an empty list filled: the item alone is green', got == (True, spread(['  x = [', '    a,', '  ],'], (1,)), soft(5, 'x = [],'), []), got)
    n = [x.replace('beta', 'betta') for x in MANY]; show(turn([ONE], n), 5); got = (tint('new')[2], tint('old'), marks()); check('an item renamed: amber in both', got == ([7, 'row:betta,'], [[5, 'word:beta']], []), got)
    o = ['foo(alpha, beta, gamma);', 'gone(x1, y1);', 'last(one, two);']; n = ['foo(alpha,', '  beta, gamma);', 'last(one, two, three);']; show(turn(o, n), 3); got = (tint('new'), tint('old'), marks()); check('a line taken away between the lines broken: red, with the mark', got == ([[5, 'soft:foo(alpha,'], [6, 'soft:beta, gamma);'], [7, 'all:, three']], [[5, 'soft:' + o[0]], [6, 'all:' + o[1]], [7, 'soft:' + o[2]]], [[7, 2, 6, 0]]), got)
    point('old', 6, wait=.45); e = eye(); check('and the code moves apart at it', e and e['red'] == [o[1]] and shift() == [[[7, 1]], [[7, 1]]], (e, shift()))
    n = ['foo(alpha,', '  beta, gamma);', 'let fresh2 = made;', 'last(one, two);']; show(turn(o, n), 3); got = (tint('new')[2], tint('old')[1], marks()); check('a line taken away and a new one at the same place: both amber, no mark', got == ([7, 'row:' + n[2]], [6, 'row:' + o[1]], []), got)
    o = ['foo(alpha,', '  beta, gamma);']; n = ['foo(alpha, beta,', '  gamma);']; show(turn(o, n), 3); got = (tint('new'), tint('old'), marks()); check('two lines broken at another place', got == (soft(5, *n), soft(5, *o), []), got)
    point('old', 5); e1 = eye(); point('old', 6); e2 = eye(); check('two old lines that begin in one new line', e1 and e2 and e1['full'] == n[:1] and e2['full'] == n, (e1, e2))
    # not broken into other lines: as it was
    show(turn(['foo(a);'], ['foo(a, b);'])); got = (flow(), tint('new'), tint('old')); check('one line for one: a word added is amber', got == (False, [[5, 'word:, b']], [[5, 'row:foo(a);']]), got)
    for name, o, n, want in (('a call changed, another added', ['foo(a, b);'], ['foo(a, c);', 'bar(b);'], ([[5, 'word:c'], [6, 'all:bar(b);']], [[5, 'word:b']], [])),
                             ('two lines changed, a third added', ['const sum = a + b;', 'return sum;'], ['const sum = a + c;', 'log(sum);', 'return sum * 2;'], ([[5, 'word:c'], [6, 'all:log(sum);'], [7, 'word:* 2']], [[5, 'word:b'], [6, 'row:return sum;']], [])),
                             ('words that stand apart', ['return x;'], ['if (ready) {', '  return first;', '}', 'call(one);', 'call(two);', 'call(three);', 'let y = x;', 'send(y);', 'stop(y);', 'done();'], None),
                             ('more words than are compared', ['  list = [' + ', '.join(f'w{i}' for i in range(700)) + '];'], ['  list = ['] + [f'    w{i},' for i in range(700)] + ['  ];'], None)):
        show(turn(o, n), 3); got = (tint('new'), tint('old'), marks()); check(name + ': not a new breaking of lines', not flow() and (got == tuple(want) if want else got[0][1][1].startswith(('word:first', 'all:w0,')) and len(got[1]) == 1 and got[1][0][1].startswith(('word:', 'row:'))), (flow(), str(got)[:600]))
    show(turn(['const el = find(one);', 'const v = pick(el, two);'], ['const el = find(one); const p = calc(one);', 'const v = pick(el, three);']), 3); check('two lines changed each in its place, the same word at the edge of both: not a new breaking', not flow() and tint('old') == [[5, 'row:const el = find(one);'], [6, 'word:two']], (flow(), tint('new'), tint('old')))
    c = turn([ONE], MANY); show(c, 5); was = tint('new'); key(pg, 'ArrowRight', .05); at(pg, 3); key(pg, 'ArrowLeft', .05); at(pg, 2); check('another commit and back: the same marks', tint('new') == was and was, tint('new'))
    # a dot left of every line with a mark, of the colour of its kind, as a bead of the thread; a removal in «стало»: on the edge of the rows
    DOTS = "q => [...document.querySelectorAll(q)].map(b => { const h = parseFloat(b.closest('.lh-sc').style.lineHeight); return [Math.floor((b.offsetTop + 2.5) / h), getComputedStyle(b).backgroundColor]; }).sort((a, b) => a[0] - b[0])"
    def dots(side): return pg.evaluate(DOTS, f'.lh-ly:not(.lh-out) .lh-pn.{side} .lh-bk b')
    GREEN, AMBER, RED = 'rgb(111, 211, 154)', 'rgb(236, 184, 104)', 'rgb(226, 118, 104)'
    show(commit(5, ('~', 'call(one, two);', 'call(one, three);'), 3, ('+', 'let a1 = 1;', 'let a2 = 2;'), 3, went(1), 3)); got = (dots('new'), dots('old'))
    check('a dot at each changed, added and removed line, one a line', got == ([[5, AMBER], [9, GREEN], [10, GREEN], [14, RED]], [[5, AMBER], [12, RED]]), got)
    got = pg.evaluate("['new', 'old'].map(s => { const w = document.querySelector('.lh-ly:not(.lh-out) .lh-pn.' + s), d = w.querySelector('.lh-bk b').getBoundingClientRect(); return [w.querySelector('.lh-code').getBoundingClientRect().left - d.left - d.width / 2, d.left - w.getBoundingClientRect().left, d.width, d.height]; })")
    check('the dot: 5 px, its middle 12 px left of the code, whole in the window', all(abs(g[0] - 12) < .6 and g[1] >= 5 and g[2:] == [5, 5] for g in got), got)
    point('new', 5, wait=.45); got = pg.evaluate(DOTS, '.lh-eye.lh-on .lh-bk b'); check('the dots are in the sharp layer too', AMBER in [c for _, c in got], got); pg.mouse.move(760, 30); time.sleep(.3)
    sp = commit(5, ('~', '  a(b);', '    a(b);'), 8); sp['h'] = []; show(sp); check('spaces alone: no dot', dots('new') == [] and dots('old') == [], (dots('new'), dots('old')))
    # the thread at the left edge, every change of the file on it (line-map.js): the sizes and colours are those of the mock-up
    if check('the map is there', pg.evaluate("typeof lhMapDraw === 'function' && !!document.querySelector('#lhMap canvas')")):
        def beads(): waits(pg, "!lhm.want && !!lhm.S && lhm.S.map.done", 'the rows of the map'); return pg.evaluate("lhm.S.map.sp.map(q => [q.a, q.b, q.k])")
        def rows(): return pg.evaluate("lhm.S.map.N")
        def seen(): return pg.evaluate("lhm.key.split(',').slice(0, 2).map(Number)")
        def must(side): return pg.evaluate("""s => { const P = lhs.w[s === 'old' ? 0 : lhs.w.length - 1], A = s === 'old' ? lhm.S.map.po : lhm.S.map.pn, mid = (P.h * .44 - P.sc.getBoundingClientRect().top + P.el.getBoundingClientRect().top) / P.lh - .5, v = [mid - P.h * .44 / P.lh + 1.4, mid + P.h * .56 / P.lh - 1.4], inv = y => { let b = 0; for (let k = 0; k < A.length; k++) if (A[k] <= y) b = k; else break; return b; }; return [inv(Math.max(0, v[0])), inv(v[1])]; }""", side)
        def stands(): return pg.evaluate("lhs.w.map(P => Math.round((P.h * .44 - P.sc.getBoundingClientRect().top + P.el.getBoundingClientRect().top) / P.lh * 20 - 10) / 20)")   # the row at .44 of each window
        def spot(m): return 90 + (m + .5) / rows() * 666
        def press(y, x=54): pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.up(); time.sleep(.05); still_(pg)
        def px(x, y): return pg.evaluate("([x, y]) => { const c = document.querySelector('#lhMap canvas'), r = c.getBoundingClientRect(), q = c.width / r.width; return [...c.getContext('2d').getImageData(Math.floor((x - r.left) * q), Math.floor((y - r.top) * q), 1, 1).data]; }", [x, y])
        ADD, CHG, DEL = 1, 2, 3; EDIT = ('~', 'call(one, two);', 'call(one, three);')
        show(commit(('+', 'let top = made;'), 20, EDIT, 20, went(2), 20, ('+', 'let a1 = 1;', 'let a2 = 2;'), 20, EDIT, went(1), 15, went(1))); got = (rows(), beads())
        check('beads: added at the start, changed, removed, added, a mixed stretch, removed at the end', got == (104, [[0, 0, ADD], [21, 21, CHG], [42, 43, DEL], [64, 65, ADD], [86, 86, CHG], [87, 87, DEL], [103, 103, DEL]]), got)
        check('the place of the thread and its zone', rect(pg, '#lhMap') == [30, 90, 46, 666] and pg.evaluate("getComputedStyle(document.getElementById('lhMap')).cursor") == pg.evaluate("getComputedStyle(document.getElementById('lhHash')).cursor"), rect(pg, '#lhMap'))
        near = lambda c, want, d=14: all(abs(a - b) <= d for a, b in zip(c, want)) and c[3] > 130
        got = [px(54, spot(m)) for m in (21, 42.5, 64.5)]; check('the colours of the beads', near(got[0], (236, 184, 104)) and near(got[1], (226, 118, 104)) and near(got[2], (111, 211, 154)), got)
        DOT = lambda m: near(px(43, spot(m)), (255, 255, 255), 3)                   # the place of the lines selected: a dot beside the thread
        got = (px(43, spot(0)), px(54, spot(0)), px(66, spot(0))); check('lines selected that changed: the dot left of the thread, on the thread the bead of its own size and colour', DOT(0) and near(got[1], (111, 211, 154)) and got[2][3] == 0, got)
        check('the light of the dot is whole on the canvas', px(27, spot(0))[3] > 0 and pg.evaluate("document.querySelector('#lhMap canvas').getBoundingClientRect().left") <= 26, (px(27, spot(0)), rect(pg, '#lhMap canvas')))
        show(commit(20, EDIT, 20)); got = (beads(), px(43, spot(0)), px(64, spot(0))); check('lines selected that did not change: the dot all the same, no bead there', got[0] == [[20, 20, CHG]] and DOT(0) and got[2][3] == 0 and not DOT(20), got)
        check('the bright part is what is on the screen', seen() == must('new') and seen()[0] == 0, (seen(), must('new'))); pg.mouse.move(760, 30); pg.mouse.wheel(0, 900); time.sleep(.1); still_(pg); check('after the wheel too', seen() == must('new') and seen()[0] > 20, (seen(), must('new')))
        r = rect(pg, '.lh-pn.old'); pg.mouse.move(r[0] + 60, r[1] + 120); time.sleep(.3); still_(pg); a1, a2 = seen(), must('old'); pg.mouse.move(760, 30); time.sleep(.2); still_(pg); check('the pointer on «было»: what is on the screen there; off it: back', a1 == a2 and a1 != seen() and seen() == must('new'), (a1, a2, seen()))
        # a bead is one to one with the marks of the code
        show(turn(['  if (a) {', '  } elseif (b) {', '    old(one);'], ['  if (a) {', '  } else if (b) {', '    fresh(two, three);', '    more(four);'])); got = beads(); check('elseif → else if is changed in the code and on the thread', got and got[0][0] <= 6 <= got[0][1] and got[0][2] == CHG, got)
        sp = commit(5, ('~', '  a(b);', '    a(b);'), 8); sp['h'] = []; show(sp); check('spaces alone: no bead', beads() == [] and rows() == 14, (beads(), rows()))
        show(turn([ONE], [x for x in MANY if 'fresh' not in x and 'extra' not in x])); check('only broken into other lines: no bead', flow() and beads() == [] and rows() == 5 + 7 + 8, (beads(), rows()))
        show(turn([ONE], MANY)); check('two items added in it: a green bead at each', beads() == [[10, 10, ADD], [12, 12, ADD]], beads())
        show(turn(['  const { alpha, beta, gamma, delta, omega, zed } = props;'], [x for x in MANY if 'fresh' not in x and 'extra' not in x])); got = beads(); check('a word taken away from the line broken: one bead of one row', flow() and len(got) == 1 and got[0][0] == got[0][1] and got[0][2] == DEL, got)
        v = commit(0, ('+', 'let a = 1;', 'let b = 2;')); v['old'] = ''; show(v); check('an empty old file: two green rows', beads() == [[0, 1, ADD]], beads())
        v = commit(40); del v['old']; show(v); check('the file has come: the thread without beads', beads() == [] and rows() == 40 and not pg.evaluate("document.getElementById('lhMap').hidden"), (beads(), rows()))
        v = commit(30, went(1), 30); pg.evaluate("a => { __fake.linehistat = () => a; lhs.got.clear(); const c = lhs.L[lhs.i]; c.n = [30, 2]; c.o = [30, 3]; lhGet(lhs.i).then(t => lhDraw(t, true)); }", v); time.sleep(.2); got = (beads(), px(43, spot(30)), px(66, spot(30))); check('a line removed among those selected: its bead on the thread, one dot in the middle of the lines of «стало»', got[0] == [[30, 30, DEL]] and DOT(30) and not DOT(29) and not DOT(31) and got[2][3] == 0, got)
        pg.evaluate("a => { const c = lhs.L[lhs.i]; c.n = [31, 0]; c.o = [31, 1]; lhs.got.clear(); lhGet(lhs.i).then(t => lhDraw(t, true)); }", v); time.sleep(.2); check('no line of «стало» selected: the dot at the lines of «было»', DOT(30) and not DOT(31), px(43, spot(30)))
        # the mouse
        LONGF = commit(100, went(6), 100, EDIT, 100, ('+', *['let fresh = made;'] * 8), 100, EDIT, 100); show(LONGF); B = beads(); N = rows(); n1 = pg.evaluate("lhm.S.map.pn[206]"); o1 = pg.evaluate("lhm.S.map.po[206]")
        press(spot(206)); check('a press on a bead: its row at .44 of both windows, the window stays', B[1] == [206, 206, CHG] and stands() == [o1, n1] and pg.evaluate('lhOn') and seen() == must('new'), (B, stands(), o1, n1))
        press(100); press(spot(206) + 4); check('4 px beside it: the same place', stands() == [o1, n1], stands()); press(spot(206) + 30, 74); m = 206 + 30 / 666 * N; check('an empty place of the thread: by its share', abs(stands()[1] - pg.evaluate("m => { const A = lhm.S.map.pn, k = Math.floor(m); return A[k] + (A[k + 1] - A[k]) * (m - k); }", m)) <= .06, (stands(), m))
        pg.mouse.move(54, spot(50)); pg.mouse.down(); mid = []
        for m in (150, 260, 380): pg.mouse.move(300, spot(m), steps=4); time.sleep(.03); mid.append(pg.evaluate('!!lhs.roll')); still_(pg); mid.append(stands()[1])
        pg.mouse.up(); check('held: the place goes with the pointer, aside of the thread too, smoothly', mid[0] and mid[1] < mid[3] < mid[5] and abs(mid[5] - pg.evaluate("lhm.S.map.pn[380]")) <= 1, mid); was = stands(); pg.mouse.move(54, spot(20)); time.sleep(.1); check('let go: it stays', stands() == was, stands())
        pg.mouse.wheel(0, 200); time.sleep(.1); still_(pg); check('the wheel over the thread turns the file', stands() != was and pg.evaluate('lhOn'), stands())
        press(spot(206)); got = drag(pg, 'new'); press(spot(206)); check('a selection in «стало» lives after a press on the thread', got and pg.evaluate('getSelection().toString()') == got, got); pg.evaluate('getSelection().removeAllRanges()')
        # the list of commits lies over the thread; the title and the hash stay over the list
        pg.evaluate("lhList(true)"); time.sleep(.6); check('the list is open: the thread is dimmed to .25', waits(pg, "getComputedStyle(document.getElementById('lhMap')).opacity === '0.25'", 'dim'))
        pg.evaluate("document.getElementById('lhRows').style.setProperty('--mh', '378px'); document.getElementById('lhRows').insertAdjacentHTML('beforeend', '<div class=\"xx\">ряд</div>'.repeat(20)); 0"); was = stands(); q = pg.evaluate("[540, 700].map(y => !!document.elementFromPoint(54, y).closest('#lhLst'))"); pg.mouse.move(54, 700); pg.mouse.down(); pg.mouse.up(); time.sleep(.1); still_(pg); check('a press on the open list over the thread is not for the thread', q == [True, True] and stands() == was and pg.evaluate('lhOn'), (q, stands())); pg.evaluate("document.querySelectorAll('#lhRows .xx').forEach(e => e.remove()); lhPlace(); lhList(false)")
        check('the title and the hash are still over the list', pg.evaluate("['lhMsg', 'lhHash'].every(i => { const r = document.getElementById(i).getBoundingClientRect(); return document.elementFromPoint(r.left + 2, r.top + r.height / 2).id === i; })"))
        # another commit, too many changes, counted in parts
        r = rect(pg, '.lh-pn.old'); pg.mouse.move(r[0] + 60, r[1] + 120); time.sleep(.3); pg.evaluate("delete __fake.linehistat; lhs.got.clear(); 0"); k = txt(pg, 'lhNum'); pg.keyboard.press('ArrowLeft' if not k.startswith('1 ') else 'ArrowRight'); time.sleep(1); still_(pg); check('another commit with the pointer on «было»: the map is its own', pg.evaluate("lhm.S === lhs.w[lhs.w.length - 1].S && lhm.S.map.done && (!lhs.ly.classList.contains('lh-f') || lhs.w.length > 1)") and seen() == must('old' if pg.evaluate("lhs.ly.classList.contains('lh-f')") else 'new'), (seen(), must('new')))
        pg.mouse.move(760, 30); show(commit(5, ('+', *[f'let x{i} = {i};' for i in range(2100)]), 5)); check('too many changes: no map', pg.evaluate("document.getElementById('lhMap').hidden"))
        MIX = lambda w: [x for i in range(60) for x in (8, ('-', *[f'  {w}{i}x{j}(alpha{j}, beta, gamma{j}, delta);' for j in range(16)]), ('+', *[f'  {w}{i}x{j}(alpha{j}, beta{j}, gamma, delta{j});' for j in range(16)]))]
        pg.evaluate("window.__now = performance.now.bind(performance); window.__t = 0; performance.now = () => __now() + (window.__t += 3); 0"); show(commit(*MIX('big'))); pg.evaluate("performance.now = __now; 0"); n = len(beads()); check('counted in parts: whole at the end', n >= 60 and pg.evaluate("lhm.S.map.h === lhm.S.H.length"), n)
        pg.evaluate("a => { const t = { ...a }; performance.now = () => __now() + (window.__t += 9); lhDraw(t, true); window.__part = [lhm.S.map.done, !!lhm.want, lhm.key.startsWith('-1,-1')]; performance.now = __now; lhMapTo(3); lhDraw(window.__next = { ok: true, old: 'a\\nb\\n', new: 'a\\nc\\n', h: [[2, 1, 2, 1]], hs: [[2, 1, 2, 1]] }, true); }", commit(*MIX('two'))); got = pg.evaluate('__part'); time.sleep(.1); check('the commit is changed while it is counted: the thread alone, then the beads of the new one', got == [False, True, True] and beads() == [[1, 1, CHG]] and rows() == 2, (got, beads()))
        # at rest and closed
        show(LONGF); pg.mouse.move(760, 30); time.sleep(.4); pg.evaluate("window.__d = 0; { const g = document.querySelector('#lhMap canvas').getContext('2d'), f = g.clearRect; g.clearRect = function (...a) { __d++; return f.apply(this, a); }; } 0"); time.sleep(2); check('open and left alone: not drawn once, no frame', pg.evaluate('__d === 0 && !lhm.want && !lhs.roll'), pg.evaluate('__d'))
        pg.mouse.wheel(0, 2); time.sleep(.1); still_(pg); check('moved by less than a row: drawn once at most', pg.evaluate('__d') <= 1, pg.evaluate('__d')); pg.mouse.wheel(0, 300); time.sleep(.1); still_(pg); check('moved: drawn', pg.evaluate('__d') > 1)
        pg.mouse.move(54, 300); pg.mouse.down(); pg.mouse.move(54, 400); key(pg, 'Escape', .05); t0 = pg.evaluate('lhs.to'); pg.mouse.move(54, 600, steps=3); time.sleep(.1); check('Esc while it is held: the closed window does not move', pg.evaluate('!lhOn && !lhs.roll && !lhm.want') and pg.evaluate('lhs.to') == t0); pg.mouse.up(); closed(pg); key(pg, 'Alt+h'); opened(pg); time.sleep(.6)
    pg.evaluate("delete __fake.linehistat; 0"); key(pg, 'Escape'); closed(pg); pick(pg, CUT - 2, CUT + 2); key(pg, 'Alt+h'); opened(pg); key(pg, 'ArrowLeft', .05); at(pg, 2); time.sleep(.6); m = marks(); point('old', CUT, wait=.45); e = eye(); check('the line taken away by a commit of its own is seen red in «стало»', [x[0] for x in m] == [CUT] and e and e['side'] == 'new' and e['red'] == [PAY[CUT]] and e['rows'] == PAY[CUT - 2:CUT + 3], e)
    # ---
    key(pg, 'Escape'); closed(pg); check('closed: nothing of the pointer is left', pg.evaluate("!lhs.eye && !lhs.tEye && !lhs.roll && lhs.px === -1 && !lhs.el")); check('no errors with the removals', not pg.errs, pg.errs)
done('line_hist')
