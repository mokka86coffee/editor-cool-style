# The selection of a long line in the system WebKit, the engine of Safari (the stand: wk/README.md): the end of the highlight, drawn by the field #ta,
# against the end of the line painted by #hl, for 250 and 1000 characters, two windows, page zoom and a screen of density 1, in the font SF Mono.
# Then three web fonts, at the start of the page and changed by the button of the menu: CHW is the real step of a glyph (WebKit sends no `loadingdone`,
# so view.js waits for the faces itself), the brackets of the heavier face keep that step, a font already loaded is drawn once.
# Last, only printed (ЗАМЕР): how long the layers differ after the window has changed its width.
#   python3 .claude/tests/wk_select.py [folder for the snapshots]
import json
from beacon_test import *

OUT = sys.argv[1] if len(sys.argv) > 1 else ''
WK = os.path.join(REPO, '.claude', 'tests', 'wk')
if sys.platform != 'darwin' or not shutil.which('swiftc'): print('wk_select: 0 passed, 0 failed (skipped, пропущено: needs macOS and swiftc)'); sys.exit(0)
probe = os.path.join(TMP, 'wkprobe')
r = subprocess.run(['sh', os.path.join(WK, 'build.sh'), probe], capture_output=True, text=True)
if not os.path.exists(probe): print(r.stderr[-1500:]); raise SystemExit('wkprobe was not built')

def script(n):
    s = '    "build:all": "' + ' && '.join(f'run-step --name part{i} --out=dist/p{i}.js' for i in range(n // 30)); return s[:n - 2] + '",'
PKG = '{\n  "name": "demo",\n  "scripts": {\n' + script(250) + '\n' + script(1000) + '\n    "z": "true"\n  }\n}\n'
JS = r"""
const nap = t => new Promise(r => setTimeout(r, t)), FONT = %d, LEN = %d;
if (localStorage.getItem('beacon-font') !== String(FONT)) { localStorage.setItem('beacon-font', FONT); location.reload(); await nap(1e6); }   // a start with this font: the script begins anew
const heard = []; for (const k of ['loading', 'loadingdone']) document.fonts.addEventListener(k, () => heard.push(k));
await nap(2500); await openFile('package.json'); await nap(800);
const wide = t => { const s = document.createElement('span'); s.textContent = t; s.style.visibility = 'hidden'; hl.appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return w; };
// the width of the text in a field with the styles of #ta: scrollWidth has the left padding, 16, and not the right one
const field = t => { const c = ta.cloneNode(); c.style.cssText = 'width:10px;height:40px;right:auto;visibility:hidden'; c.value = t; edIn.appendChild(c); const w = c.scrollWidth - 16; c.remove(); return w; };
document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', bubbles: true, cancelable: true })); await nap(300);
//--
const n = ta.value.split('\n').findIndex(l => l.length === LEN), l = lineText(n, ta.value);
ta.focus({ preventScroll: true }); ta.setSelectionRange(starts[n], starts[n + 1] - 1);
const inField = field(l), light = Math.min(inField, ta.clientWidth - 16); edBody.scrollLeft = light - edWidth() * .6; await nap(700);   // the end of the highlight in view, for the snapshot
const rg = document.createRange(); rg.selectNodeContents(hl.children[rowOf(n) - hlTop]);
const text = Math.max(...[...rg.getClientRects()].map(x => x.right)) - hl.getBoundingClientRect().left - 16;
const bold = t => { const s = document.createElement('span'); s.textContent = t; s.style.cssText = 'visibility:hidden;letter-spacing:var(--code-bls);font-weight:' + (+getComputedStyle(hl).fontWeight + 100); hl.appendChild(s); const w = s.getBoundingClientRect().width; s.remove(); return w; };
const out = { font: FONTS[fi][0], fs: getComputedStyle(hl).fontSize, dpr: devicePixelRatio, w: innerWidth, CHW, stepHl: wide('0'.repeat(1000)) / 1000, stepBold: bold('(),.;[]{}ab'.repeat(40)) / 440, stepTa: field('0'.repeat(1000)) / 1000,
  text, field: inField, light, scrollWidth: ta.scrollWidth, clientWidth: ta.clientWidth, scrollLeft: ta.scrollLeft, edIn: edIn.style.width, heard: heard.join() };
return out;
"""
srv = start(build(), project({'package.json': PKG}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); n, v = cookie(srv.url)
def run(font, length, *a, png='', js=JS):
    f = os.path.join(TMP, 'probe.js'); open(f, 'w', encoding='utf-8').write(js % (font, length))
    r = subprocess.run([probe, origin(srv.url) + '/', f, '--cookie', f'{n}={v}', *a] + (['--png', os.path.join(OUT, png)] if OUT and png else []), capture_output=True, text=True)
    try: return json.loads(r.stdout)
    except ValueError: raise SystemExit('wkprobe: ' + (r.stderr or r.stdout)[-600:])
def told(o): return f"шаг #hl {o['stepHl']:.3f}, #ta {o['stepTa']:.3f}, CHW {o['CHW']:.3f}; строка {o['text']:.1f}, подсветка {o['light']:.1f} px; edIn {o['edIn']}, scrollLeft {o['scrollLeft']}"
for a in (['--size', '1728x1000'], ['--size', '1440x900'], ['--size', '1728x1000', '--zoom', '1.25'], ['--size', '1728x1000', '--dpr', '1']):
    for length in (250, 1000):
        o = run(0, length, *a, png='wk-select-before.png' if a[1:] == ['1728x1000'] and length == 250 else '')
        check(f"{o['font']} {length} {' '.join(a)}: the highlight ends with the line", abs(o['text'] - o['light']) < o['stepHl'], told(o)); print('ЗАМЕР', length, *a, told(o))
def web(o, how):
    check(f"{o['font']} {how}: CHW is the step of the glyph", abs(o['CHW'] - o['stepHl']) < .02, told(o))
    check(f"{o['font']} {how}: heavier brackets keep the step", abs(o['stepBold'] - o['stepHl']) < .02, f"{o['stepBold']:.3f} / {o['stepHl']:.3f}")
    check(f"{o['font']} {how}: the highlight ends with the line of 1000", abs(o['text'] - o['light']) < o['stepHl'], f"не подсвечено {(o['text'] - o['light']) / o['stepHl']:.1f} зн.")
    print('ЗАМЕР', o['font'], how, told(o), 'события шрифтов:', o['heard'] or 'нет')
for font in (1, 2, 6): web(run(font, 1000, '--size', '1728x1000', png='wk-select-webfont.png' if font == 1 else ''), 'at the start')
# the same page, the font changed by its button: up to each of the three, and once more to a font that is loaded
head, body = JS.split('//--\n')
LIVE = head + r"""
const all = [], shot = async () => {
""" + body + r"""};
for (const f of [1, 2, 6]) { while (fi !== f) $('fontBtn').click(); await nap(900); all.push(await shot()); }
let draws = 0; drawAfter.push(() => draws++);
$('fontBtn').dispatchEvent(new MouseEvent('click', { shiftKey: true, bubbles: true })); await nap(900); $('fontBtn').click(); await nap(900); draws = 0;
setFont(fi); await nap(900); return { all, draws };
"""
o = run(0, 1000, '--size', '1728x1000', js=LIVE)
for x in o['all']: web(x, 'changed on the page')
check('a font already loaded is drawn once', o['draws'] == 1, str(o['draws']))
WIDER = head + r"""
webkit.messageHandlers.wk.postMessage({ size: [1728, 900] }); const t0 = performance.now(), seen = []; let last = '';
while (performance.now() - t0 < 1200) { await new Promise(requestAnimationFrame); const s = `ширина ${innerWidth}: шаг ${wide('0'.repeat(1000)).toFixed(0)}/1000, CHW ${CHW.toFixed(3)}, LH ${LH}`; if (s !== last) { last = s; seen.push(Math.round(performance.now() - t0) + ' мс ' + s); } }
return seen; // %d %d
""".replace('// %d %d', '')
for font in (0, 1): print('ЗАМЕР окно 1440→1728, шрифт', font, '|', ' | '.join(run(font, 1000, '--size', '1440x900', js=WIDER)))
stop(srv); done('wk_select')
