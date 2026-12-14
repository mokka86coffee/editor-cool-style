# F13 (level 1): completion from the open file and the other tabs (js/editor/complete.js). Shown after 2 typed characters of a name; the
# names nearest the caret first, exact case above, then the other tabs (with the tab's name); the typed word itself is not offered; Tab and
# Enter insert, one step of undo; ↓ picks the next; Esc closes until a new word; a click on a row inserts; none in a comment or a string;
# with the box closed Tab, Enter and the arrows do what they did; a click in the code closes it; typing in 5000 lines within +25 %.
#   python3 .claude/tests/f13.py        (F13_SHOT=<dir>: f13-a.png «лёд» + Martian Mono + one size up, f13-b.png the box ×2, f13-c.png default theme)
import subprocess
from beacon_test import *

APP = '\n'.join(['const alphaFar = 1;', 'function run() {', '  return 0;', '}', '', '', '', '', 'const alphaNear = 2;', 'let AlphaCase = 3;', '']) + '\n'
OTHER = 'export const alphaTab = 1;\nexport const zeta = 2;\n'
LONG = 'v' + 'a' * 40
BIG = ''.join(f'export const item{i} = {i}; // {LONG} filler line {i}\n' for i in range(5000))
REACT = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f13_sample.tsx')).read() if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f13_sample.tsx')) else ''
d = project({'app.ts': APP, 'other.ts': OTHER, 'big.ts': BIG, 'view.tsx': REACT or 'export {}\n'})
SHOT = os.environ.get('F13_SHOT')

def names(pg):                                                               # after a frame: the box is painted in the next one (headless frames come only when asked)
    pg.evaluate("new Promise(r => requestAnimationFrame(() => r()))"); return ev(pg, "CMP.open ? CMP.items.map(x => x.w) : null")
def to_end(pg): pg.focus('#ta'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); ta.dispatchEvent(new Event('keyup')); })()"); time.sleep(.05)
def last(pg): return text(pg).split('\n')[-1]
def reset(pg):
    key(pg, 'Escape'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(0, ta.value.length); })()"); pg.keyboard.insert_text(APP); time.sleep(.5); to_end(pg)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'other.ts'); open_file(pg, 'app.ts'); to_end(pg)
    pg.keyboard.type('a'); time.sleep(.2)
    check('one character: no box', names(pg) is None, names(pg))
    pg.keyboard.type('l'); time.sleep(.2)
    check('two characters: the box, nearest first, exact case above, then the other tab', names(pg) == ['alphaNear', 'alphaFar', 'AlphaCase', 'alphaTab'], names(pg))
    check('the other tab is named, the file is not', ev(pg, "CMP.items.map(x => x.src)") == ['', '', '', 'other.ts'], ev(pg, "CMP.items.map(x => x.src)"))
    check('the box is on screen near the caret, the typed part marked', ev(pg, "(() => { const r = $('cmp').getBoundingClientRect(); return r.width > 40 && r.bottom <= innerHeight && $('cmp').querySelectorAll('.cp-i b').length === 4 && $('cmp').querySelector('.cp-i b').textContent === 'al'; })()"))
    key(pg, 'Tab'); check('Tab inserts the first', last(pg) == 'alphaNear' and names(pg) is None, last(pg))
    key(pg, 'Meta+z'); check('one undo: back to the typed part', last(pg) == 'al', last(pg))
    reset(pg); pg.keyboard.type('al'); time.sleep(.2); key(pg, 'ArrowDown')
    check('↓ picks the second, the caret stays', ev(pg, "CMP.i") == 1 and ev(pg, "ta.selectionStart") == len(text(pg)), ev(pg, "CMP.i"))
    key(pg, 'Enter'); check('Enter inserts the picked one, no line break', text(pg).endswith('\nalphaFar'), repr(text(pg)[-20:]))
    pg.keyboard.type('p'); time.sleep(.2); check('a name typed on: no box when nothing else starts so', names(pg) is None, names(pg))
    reset(pg); pg.keyboard.type('alp'); time.sleep(.6)
    check('the typed word itself is not offered', names(pg) is not None and 'alp' not in names(pg), names(pg))
    key(pg, 'Escape'); check('Esc closes', names(pg) is None)
    pg.keyboard.type('h'); time.sleep(.2); check('closed until a new word', names(pg) is None)
    pg.keyboard.type(' al'); time.sleep(.2); check('a new word: the box again', names(pg) is not None, names(pg))
    want = ev(pg, "CMP.items[2].w"); r = ev(pg, "(() => { const r = $('cmp').querySelectorAll('.cp-i')[2].getBoundingClientRect(); return [r.left + 10, r.top + r.height / 2]; })()")
    pg.mouse.click(*r); time.sleep(.2); check('a click on a row inserts it', last(pg) == 'alph ' + want and names(pg) is None, [last(pg), want])
    pg.keyboard.type(' al'); time.sleep(.2); b = ev(pg, "(() => { const r = edBody.getBoundingClientRect(); return [r.left + 300, r.top + 30]; })()")
    pg.mouse.click(*b); time.sleep(.2); check('a click in the code closes it', names(pg) is None)
    reset(pg); pg.keyboard.type('// al'); time.sleep(.2); check('none in a comment', names(pg) is None, names(pg))
    reset(pg); pg.keyboard.type("x = 'al"); time.sleep(.2); check('none in a string', names(pg) is None, names(pg))
    reset(pg); pg.keyboard.type('alp'); time.sleep(.2); key(pg, 'Shift+ArrowLeft'); check('a selection closes it', names(pg) is None)
    reset(pg); pg.keyboard.type('zq'); time.sleep(.2); check('no candidates: no box', names(pg) is None)
    key(pg, 'Tab'); check('closed box: Tab indents as before', last(pg) == 'zq  ', repr(last(pg)))
    pg.keyboard.type('{'); key(pg, 'Enter'); check('closed box: Enter breaks and indents as before', text(pg).endswith('zq  {\n  \n}'), repr(text(pg)[-16:]))
    l0 = ev(pg, "caret()[0]"); key(pg, 'ArrowUp'); check('closed box: ↑ moves the caret', ev(pg, "caret()[0]") == l0 - 1)
    reset(pg); pg.keyboard.type('al'); time.sleep(.2); key(pg, 'ArrowLeft'); check('← closes it', names(pg) is None)

    open_file(pg, 'big.ts'); time.sleep(.5)
    TYPE = """async () => { ta.focus(); ta.setSelectionRange(starts[2500], starts[2500]); document.execCommand('insertText', false, '\\n'); ta.setSelectionRange(starts[2500], starts[2500]);
      let s = 0; const w = 'v' + 'a'.repeat(29); for (let k = 0; k < 30; k++) { const t0 = performance.now(); document.execCommand('insertText', false, w[k]);
        await new Promise(r => requestAnimationFrame(() => r())); s += performance.now() - t0; await new Promise(r => setTimeout(r, 40)); } return [s, CMP.open]; }"""
    pg.evaluate(TYPE); on, off, seen = [], [], []
    for want in (0, 1, 1, 0, 0, 1, 1, 0):
        ev(pg, f"CMP.off = {'false' if want else 'true'}; cmpClose()"); time.sleep(.4); r = pg.evaluate(TYPE); (on if want else off).append(r[0]); want and seen.append(r[1]); time.sleep(.4)
    ev(pg, "CMP.off = false; cmpClose()"); med = lambda x: sorted(x)[len(x) // 2 - 1:len(x) // 2 + 1]; ta_, tb = sum(med(off)) / 2, sum(med(on)) / 2
    print(f'      typing 30 keys in 5000 lines (input to next frame): box off {ta_:.1f} ms, on {tb:.1f} ms')
    check('5000 lines: the box stays open while typing', all(seen), seen)
    check('5000 lines: typing with the box within +25 % (or +2 ms) of typing without', tb <= max(ta_ * 1.25, ta_ + 2), [off, on])

    if SHOT and REACT:
        ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'лёд')); setFont(FONTS.findIndex(f => f[0] === 'Martian Mono')); setSize(1)"); time.sleep(.3)
        open_file(pg, 'view.tsx'); time.sleep(.4)
        ev(pg, "(() => { const v = ta.value, i = v.indexOf('/*CARET*/'); ta.focus(); ta.setSelectionRange(i, i + 9); })()"); pg.keyboard.press('Backspace'); time.sleep(.6)
        pg.keyboard.type('se'); time.sleep(.3); key(pg, 'ArrowDown'); time.sleep(.4); pg.mouse.move(5, 5)
        print('      shot names:', names(pg))
        pg.screenshot(path=os.path.join(SHOT, 'f13-a.png'))
        r = ev(pg, "(() => { const r = $('cmp').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        bp = os.path.join(SHOT, 'f13-b.png'); pg.screenshot(path=bp, clip=dict(x=max(0, r[0] - 60), y=max(0, r[1] - 40), width=r[2] + 120, height=r[3] + 80))
        subprocess.run(['sips', '-z', str(int(r[3] + 80) * 2), str(int(r[2] + 120) * 2), bp], capture_output=True)
        ev(pg, "setTheme(0)"); time.sleep(.5); pg.screenshot(path=os.path.join(SHOT, 'f13-c.png'))
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f13')
