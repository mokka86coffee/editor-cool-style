# The model of the terminal's screen (web/js/tools/term-screen.js) by itself: an empty page, only that file in it, no server. The output of
# programs goes straight into the model and is read back as the text of rows, the styles of cells and the cursor. The main property: any
# stream cut in two at any place, or fed byte by byte, gives the same screen as the whole one.
#   python3 .claude/tests/term_screen.py
import base64, json
from beacon_test import *

HELP = r"""
window.enc = s => new TextEncoder().encode(s);
window.mk = (s, c = 10, r = 4, o) => { const m = termScreen(c, r, o); m.out = m.feed(s); return m; };
window.show = m => m.rows.map(r => m.text(r));
window.pos = m => { const c = m.cursor(); return [c.x, c.y]; };
window.sty = (m, y, x) => { const s = m.styles[m.rows[y].st[x]]; return [s.fg, s.bg, s.at]; };
// everything a reader can see, with the styles by value: their numbers may differ between two models
window.dump = m => { const row = r => [r.ch.join('|'), [...r.st].map(i => Object.values(m.styles[i]).join()).join(' '), r.cont, r.over]; return JSON.stringify([m.hist.map(row), m.rows.map(row), m.cursor(), m.alt, m.base, m.full, m.app, m.keypad, m.focus, m.shape, m.mouse, m.sgr]); };
window.b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
"""
E = '\x1b'
S4 = 'a\r\nb\r\nc\r\nd'
# short records in the shape of real programs: zsh with starship, npm, less, vim, git
STREAMS = {
    'prompt': f'{E}[1m{E}[7m%{E}[27m{E}[1m{E}[0m' + ' ' * 39 + f'\r \r\r{E}[0m{E}[27m{E}[24m{E}[J\r\n{E}[1;36mпроект{E}[0m on {E}[1;35m\ue0a0 main{E}[0m {E}[1;31m[!?]{E}[0m\r\n{E}[1;32m❯{E}[0m {E}[K{E}[?2004h{E}[4mg{E}[24m\b{E}[32mgi{E}[32mt{E}[39m{E}[90m status{E}[39m{E}[7D{E}[?2004l\r\r\n',
    'progress': f'⠋ reify:lodash: 10%\r{E}[2K⠙ reify:react: 55% {E}[32m###{E}[39m\r{E}[2K{E}[1A{E}[2K{E}[Gadded 12 packages\r\n{E}[?25l{E}[?25h✔ готово\r\n',
    'alt': f'до\r\n{E}[?1049h{E}[22;0;0t{E}[?1h{E}={E}[H{E}[2J{E}[1;1Hстрока 1{E}[2;1H{E}[94m~{E}[0m{E}[4;1H{E}[7m(END){E}[27m{E}[K\r{E}[K{E}[?1l{E}>{E}[?1049l{E}[23;0;0tпосле',
    'vim': f'{E}[?1049h{E}[>4;2m{E}[?1h{E}={E}[?2004h{E}[1;4r{E}[?12h{E}[?12l{E}[27m{E}[23m{E}[29m{E}[m{E}[H{E}[2J{E}[2;1H▽{E}[6n{E}[2;1H  {E}[1;1H{E}[>c{E}]10;?\x07{E}]11;?{E}\\{E}P+q436f{E}\\{E}[33m  1 {E}[mконст 😀 = 漢字;{E}[3;5H{E}[1L{E}[2M{E}[2@ab{E}[3P{E}[5X',
    'colors': f'{E}[38;5;208;48;2;1;2;3mA{E}[38:2::9:8:7mB{E}[4:3;58:5:1mC{E}[0%mD{E}[>4;2mE{E}[me\u0301👩\u200d💻{E}(B{E}]0;имя \U0001f600{E}\\F',
    'wrap': 'абвгдежзий' * 14 + '\r\n' + '漢' * 45 + '\tx\by\r\nend',
}
def j(pg, js, *a): return pg.evaluate(js, *a)
def eq(name, got, want): return check(name, got == want, f'{got!r} != {want!r}')

with browser() as br:
    pg = br.new_page(); pg.set_content('<!doctype html><meta charset="utf-8">'); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_script_tag(path=os.path.join(REPO, 'web/js/tools/term-screen.js')); pg.add_script_tag(content=HELP)
    def scr(s, c=10, r=4): return j(pg, "([s, c, r]) => { const m = mk(s, c, r); return [show(m), pos(m)]; }", [s, c, r])
    def style(s, y=0, x=0): return j(pg, "([s, y, x]) => sty(mk(s), y, x)", [s, y, x])
    eq('the model loads by itself and makes no DOM', j(pg, "[document.body.childElementCount, typeof termScreen, typeof termWidth]"), [0, 'function', 'function'])

    # ---- the sequences, one by one: the text of the rows and the cursor
    for name, s, rows, cur in [
        ('plain text', 'abc', ['abc', '', '', ''], [3, 0]),
        (r'\r writes over', 'abc\rX', ['Xbc', '', '', ''], [1, 0]),
        (r'\n keeps the column, \r\n does not', 'ab\ncd\r\nef', ['ab', '  cd', 'ef', ''], [2, 2]),
        (r'\b steps back', 'abc\b\bX', ['aXc', '', '', ''], [2, 0]),
        (r'\b stops at the edge', 'a\b\b\bX', ['X', '', '', ''], [1, 0]),
        (r'\t goes to the next stop of 8', 'a\tb', ['a       b', '', '', ''], [9, 0]),
        (r'\t stops at the last column', 'a\t\t\tb', ['a        b', '', '', ''], [9, 0]),
        ('CUU', f'a\r\nb\r\nc{E}[2AX', ['aX', 'b', 'c', ''], [2, 0]),
        ('CUD', f'a{E}[2BX', ['a', '', ' X', ''], [2, 2]),
        ('CUF, none and 0 are 1', f'a{E}[CX{E}[0CY{E}[2CZ', ['a X Y  Z', '', '', ''], [8, 0]),
        ('CUB', f'abc{E}[2DX', ['aXc', '', '', ''], [2, 0]),
        ('moves stop at the edges', f'{E}[99B{E}[99CX{E}[99A{E}[99DY', ['Y', '', '', '         X'], [1, 0]),
        ('CUP', f'{E}[2;3HX{E}[HY{E}[3HZ', ['Y', '  X', 'Z', ''], [1, 2]),
        ('CUP by f', f'{E}[2;3fX', ['', '  X', '', ''], [3, 1]),
        ('CHA', f'abcd{E}[2GX{E}[GY', ['YXcd', '', '', ''], [1, 0]),
        ('VPA keeps the column', f'ab{E}[3dX', ['ab', '', '  X', ''], [3, 2]),
        ('ED 0', f'abc\r\ndef\r\nghi{E}[2;2H{E}[J', ['abc', 'd', '', ''], [1, 1]),
        ('ED 1', f'abc\r\ndef\r\nghi{E}[2;2H{E}[1J', ['', '  f', 'ghi', ''], [1, 1]),
        ('ED 2 keeps the cursor', f'abc\r\ndef{E}[2J', ['', '', '', ''], [3, 1]),
        ('EL 0', f'abcdef{E}[3G{E}[K', ['ab', '', '', ''], [2, 0]),
        ('EL 1', f'abcdef{E}[3G{E}[1K', ['   def', '', '', ''], [2, 0]),
        ('EL 2', f'abcdef{E}[3G{E}[2K', ['', '', '', ''], [2, 0]),
        ('ICH', f'abcdefghij{E}[3G{E}[2@', ['ab  cdefgh', '', '', ''], [2, 0]),
        ('DCH', f'abcdefghij{E}[3G{E}[2P', ['abefghij', '', '', ''], [2, 0]),
        ('ECH', f'abcdef{E}[3G{E}[2X', ['ab  ef', '', '', ''], [2, 0]),
        ('IL', f'a\r\nb\r\nc\r\nd{E}[2;1H{E}[2L', ['a', '', '', 'b'], [0, 1]),
        ('DL', f'a\r\nb\r\nc\r\nd{E}[2;1H{E}[2M', ['a', 'd', '', ''], [0, 1]),
        ('counts over the screen', f'abc\r\nd{E}[1;2H{E}[99P{E}[99@{E}[99X{E}[2H{E}[99L{E}[99M', ['a', '', '', ''], [0, 1]),
        ('DECSC and DECRC', f'ab{E}7{E}[3;5HX{E}8Y', ['abY', '', '    X', ''], [3, 0]),
        ('the same by CSI s and u', f'ab{E}[s{E}[3;5HX{E}[uY', ['abY', '', '    X', ''], [3, 0]),
        ('the last row scrolls', '1\r\n2\r\n3\r\n4\r\n5', ['2', '3', '4', '5'], [1, 3]),
        ('?7l: no wrap, the last column is written over', f'{E}[?7l0123456789XY', ['012345678Y', '', '', ''], [9, 0]),
        ('?7h: wraps again', f'{E}[?7l{E}[?7h0123456789XY', ['0123456789', 'XY', '', ''], [2, 1]),
        # the deferred wrap
        ('a full row: the cursor waits in the last column', '0123456789', ['0123456789', '', '', ''], [9, 0]),
        ('the next character wraps', '0123456789X', ['0123456789', 'X', '', ''], [1, 1]),
        (r'full row, \r\n: no empty row', '0123456789\r\nX', ['0123456789', 'X', '', ''], [1, 1]),
        (r'full row, \r: the same row', '0123456789\rX', ['X123456789', '', '', ''], [1, 0]),
        (r'full row, \b: from the last column', '0123456789\bX', ['01234567X9', '', '', ''], [9, 0]),
        ('full row, EL 0: the last character stays', f'0123456789{E}[K', ['0123456789', '', '', ''], [9, 0]),
        ('a colour does not undo the wait', f'0123456789{E}[31mX', ['0123456789', 'X', '', ''], [1, 1]),
        ("zsh's % on an empty row leaves nothing", '%' + ' ' * 9 + f'\r \r{E}[J$ ', ['$', '', '', ''], [2, 0]),
        ("zsh's % after an unfinished line", 'abc%' + ' ' * 9 + f'\r \r{E}[J$ ', ['abc%', '$', '', ''], [2, 1]),
        # what is not supported goes by in silence
        ('unknown CSI', f'a{E}[5!p{E}[?2004h{E}[?1;4r{E}[22;0;0t{E}[99zb', ['ab', '', '', ''], [2, 0]),
        ('ESC[1 A with a blank inside is not CUU', f'a\r\n{E}[1 Ab', ['a', 'b', '', ''], [1, 1]),
        ('unknown ESC and charsets', f'a{E}(B{E})0{E}={E}>{E}Zb', ['ab', '', '', ''], [2, 0]),
        ('OSC by BEL and by ST', f'a{E}]0;title\x07b{E}]8;;http://x{E}\\c', ['abc', '', '', ''], [3, 0]),
        ('DCS, APC, PM, SOS', f'a{E}P1$r\x07q{E}\\b{E}_G{E}\\c{E}^x{E}\\d{E}Xy{E}\\e', ['abcde', '', '', ''], [5, 0]),
        ('CAN breaks a sequence off', f'a{E}[12\x18b{E}]0;t\x18c', ['abc', '', '', ''], [3, 0]),
        ('ESC inside a sequence starts anew', f'a{E}[12{E}[2Cb{E}]0;t{E}[Cc', ['a  b c', '', '', ''], [6, 0]),
        ('a control inside a sequence works', f'abc{E}[\r2CX', ['abX', '', '', ''], [3, 0]),
        ('other controls are dropped', 'a\x00\x01\x07\x0e\x0f\x7f\x85b', ['ab', '', '', ''], [2, 0]),
        # the width of characters
        ('Cyrillic is 1', 'привет', ['привет', '', '', ''], [6, 0]),
        ('East Asian is 2', '漢字', ['漢字', '', '', ''], [4, 0]),
        ('emoji is 2', '😀✅', ['😀✅', '', '', ''], [4, 0]),
        ('starship and spinner signs are 1', '❯✔⠋\ue0a0│', ['❯✔⠋\ue0a0│', '', '', ''], [5, 0]),
        ('combining is 0, in the cell before', 'e\u0301й\u0306x', ['e\u0301й\u0306x', '', '', ''], [3, 0]),
        ('combining after a full row stays in it', '0123456789\u0301', ['0123456789\u0301', '', '', ''], [9, 0]),
        ('combining at the start of the screen is dropped', '\u0301a', ['a', '', '', ''], [1, 0]),
        ('a wide one does not fit: wraps whole', '012345678漢', ['012345678', '漢', '', ''], [2, 1]),
        ('half of a wide one written over', '漢字\rX', ['X 字', '', '', ''], [1, 0]),
        ('the other half written over', f'漢字{E}[2GX', [' X字', '', '', ''], [2, 0]),
        ('DCH and ECH through a wide one', f'漢字ab{E}[2G{E}[P{E}[2G{E}[X', ['   ab', '', '', ''], [1, 0]),
        # the scrolling region
        ('DECSTBM: the cursor goes home', f'ab{E}[2;3rX', ['Xb', '', '', ''], [1, 0]),
        ('DECSTBM: a region of one row or upside down is not taken', f'{S4}{E}[3;2r{E}[2;2rX', ['a', 'b', 'c', 'dX'], [2, 3]),
        ('LF at the bottom of the region moves only the region', f'{S4}{E}[2;3r{E}[3;1H\nX', ['a', 'c', 'X', 'd'], [1, 2]),
        ('a wrap at the bottom of the region too', f'{S4}{E}[2;3r{E}[3;1H0123456789X', ['a', '0123456789', 'X', 'd'], [1, 2]),
        ('LF in the last row below the region moves nothing', f'{S4}{E}[1;2r{E}[4;1H\nX', ['a', 'b', 'c', 'X'], [1, 3]),
        ('ESC[r: the whole screen again', f'{S4}{E}[2;3r{E}[r{E}[4;1H\nX', ['b', 'c', 'd', 'X'], [1, 3]),
        ('a region lower than the screen ends with it', f'{S4}{E}[2;99r{E}[4;1H\nX', ['a', 'c', 'd', 'X'], [1, 3]),
        ('RI goes up', f'{S4}{E}[3;1H{E}MX', ['a', 'X', 'c', 'd'], [1, 1]),
        ('RI in the first row moves all down', f'{S4}{E}[H{E}MX', ['X', 'a', 'b', 'c'], [1, 0]),
        ('RI at the top of the region', f'{S4}{E}[2;3r{E}[2;1H{E}MX', ['a', 'X', 'b', 'd'], [1, 1]),
        ('RI in the first row above the region moves nothing', f'{S4}{E}[2;3r{E}[H{E}MX', ['X', 'b', 'c', 'd'], [1, 0]),
        ('IND and NEL', f'ab{E}DX{E}EY', ['ab', '  X', 'Y', ''], [1, 2]),
        ('IL inside the region', f'{S4}{E}[1;3r{E}[2;1H{E}[L', ['a', '', 'b', 'd'], [0, 1]),
        ('DL inside the region', f'{S4}{E}[1;3r{E}[2;1H{E}[9M', ['a', '', '', 'd'], [0, 1]),
        ('IL and DL outside the region do nothing', f'{S4}{E}[2;3r{E}[4;1H{E}[L{E}[M', S4.split('\r\n'), [0, 3]),
        ('SU', f'{S4}{E}[2S', ['c', 'd', '', ''], [1, 3]), ('SD', f'{S4}{E}[T', ['', 'a', 'b', 'c'], [1, 3]),
        ('SU in the region', f'{S4}{E}[2;3r{E}[S', ['a', 'c', '', 'd'], [0, 0]), ('SD in the region', f'{S4}{E}[2;3r{E}[9T', ['a', '', '', 'd'], [0, 0]),
        ('ESC[1;1;1;1;1T is about the mouse', f'{S4}{E}[1;1;1;1;1T', S4.split('\r\n'), [1, 3]),
        ('CUU and CUD stop at the edges of the region', f'{E}[2;3r{E}[3;1H{E}[9AX{E}[9BY', ['', 'X', ' Y', ''], [2, 2]),
        ('and go past it from outside', f'{E}[2;3r{E}[9BX', ['', '', 'X', ''], [1, 2]), ('CUU from below stops at its top', f'{E}[2;3r{E}[4;1H{E}[9AX', ['', 'X', '', ''], [1, 1]),
        ('?6: rows are counted from the region and stay in it', f'{S4}{E}[2;3r{E}[?6hX{E}[9;2HY{E}[dZ', ['a', 'X Z', 'cY', 'd'], [3, 1]),
        ('?6l: from the screen again', f'{S4}{E}[2;3r{E}[?6h{E}[?6lX', ['X', 'b', 'c', 'd'], [1, 0]),
        ('DECSC keeps ?6 and the lines, DECRC gives them back', f'{E}[2;3r{E}[?6h{E}(0{E}7{E}[?6l{E}(B{E}8q{E}[Hq', ['', '─', '', ''], [1, 1]),
        # the tab stops
        ('HTS', f'{E}[4G{E}H\r\tX\tY', ['   X    Y', '', '', ''], [9, 0]), ('TBC of one stop', f'{E}[9G{E}[g\r\tX', ['         X', '', '', ''], [9, 0]),
        ('TBC of all, a new one is kept', f'{E}[3g{E}[6G{E}H\r\tX\tY', ['     X   Y', '', '', ''], [9, 0]),
        ('CHT', f'{E}[4G{E}H\r{E}[2IX', ['        X', '', '', ''], [9, 0]), ('CBT', f'0123456789{E}[ZX{E}[9ZY', ['Y1234567X9', '', '', ''], [1, 0]),
        # the lines of DEC
        ('ESC(0: lines, ESC(B: letters', f'{E}(0lqkx{E}(Bqx', ['┌─┐│qx', '', '', ''], [6, 0]), ('all the signs', f'{E}(0jmntuvwa~', ['┘└┼├┤┴┬▒·', '', '', ''], [9, 0]),
        ('SO takes G1, SI goes back', f'{E})0q\x0eq\x0fq', ['q─q', '', '', ''], [3, 0]), ('capitals, digits and Cyrillic stay', f'{E}(0AZ09я', ['AZ09я', '', '', ''], [5, 0]),
        ('ESC(A is not lines', f'{E}(0{E}(Aq', ['q', '', '', ''], [1, 0]),
        # REP
        ('REP', f'ab{E}[3bc', ['abbbbc', '', '', ''], [6, 0]), ('REP of a wide one and of a line', f'漢{E}[b{E}(0q{E}[2b', ['漢漢───', '', '', ''], [7, 0]),
        ('REP wraps', f'-{E}[11b', ['----------', '--', '', ''], [2, 1]), ('REP with nothing before', f'{E}[5bx', ['x', '', '', ''], [1, 0]),
    ]: eq(name, scr(s), [rows, cur])

    # ---- styles: [fg, bg, bits]
    B = j(pg, "termScreen.AT")
    rgb = lambda r, g, b: 0x1000000 | r << 16 | g << 8 | b
    for name, s, want in [
        ('no colour', 'a', [-1, -1, 0]), ('30–37 and 40–47', f'{E}[31;42ma', [1, 2, 0]), ('90–97 and 100–107', f'{E}[91;102ma', [9, 10, 0]), ('39 and 49', f'{E}[31;42m{E}[39;49ma', [-1, -1, 0]),
        ('256', f'{E}[38;5;208;48;5;17ma', [208, 17, 0]), ('truecolor', f'{E}[38;2;1;2;3;48;2;4;5;6ma', [rgb(1, 2, 3), rgb(4, 5, 6), 0]),
        ('256 and truecolor by colons', f'{E}[38:5:208;48:2::4:5:6ma', [208, rgb(4, 5, 6), 0]), ('truecolor by colons, short form', f'{E}[38:2:4:5:6ma', [rgb(4, 5, 6), -1, 0]),
        ('what follows a 256 colour is read', f'{E}[38;5;208;1ma', [208, -1, B['BOLD']]), ('a cut colour changes nothing', f'{E}[31m{E}[38;5ma', [1, -1, 0]),
        ('all the bits', f'{E}[1;2;3;4;5;7;8;9ma', [-1, -1, sum(B.values())]), ('and each one off', f'{E}[1;2;3;4;5;7;8;9m{E}[22;23;24;25;27;28;29ma', [-1, -1, 0]),
        ('0 and an empty m reset', f'{E}[1;31;42m{E}[ma', [-1, -1, 0]), ('an empty parameter is 0', f'{E}[1;31;;4ma', [-1, -1, B['UNDER']]),
        ('4:3 is underline, 4:0 is none', f'{E}[4:3ma', [-1, -1, B['UNDER']]), ('4:0', f'{E}[4m{E}[4:0ma', [-1, -1, 0]), ('58 takes its colour with it', f'{E}[58;5;1;3ma', [-1, -1, B['ITALIC']]),
        ('ESC[>4;2m and ESC[0%m are not colours', f'{E}[31m{E}[>4;2m{E}[0%ma', [1, -1, 0]), ('ESC[?4m is not either', f'{E}[?4ma', [-1, -1, 0]),
        ('DECRC gives the colour back', f'{E}[31m{E}7{E}[32m{E}8a', [1, -1, 0]), ('erased cells keep the background only', f'{E}[1;31;42m{E}[K', [-1, 2, 0]),
    ]: eq('style: ' + name, style(s), want)
    eq('style: a style is one number, shared', j(pg, f"(() => {{ const m = mk('{E}[31ma{E}[0mb{E}[31mc{E}[32md'), s = m.rows[0].st; return [s[0] === s[2], s[1], s[0] !== s[3]]; }})()"), [True, 0, True])
    eq('style: endless new colours do not pile up', j(pg, f"(() => {{ const m = mk('', 10, 4, {{limit: 20}}); for (let i = 0; i < 30000; i++) m.feed('{E}[38;2;' + (i >> 16) + ';' + (i >> 8 & 255) + ';' + (i & 255) + 'mx\\r\\n'); const s = m.styles[m.rows[2].st[0]]; return [m.styles.length <= 8192, s.fg]; }})()"), [True, 0x1000000 | 29999])

    eq('style: numbers given out again never repaint a row in use', j(pg, f"(() => {{ const m = mk('', 10, 4, {{limit: 20}}), bad = []; for (let i = 0; i < 9000; i++) {{ m.feed('{E}[38;2;1;' + (i >> 8) + ';' + (i & 255) + ';48;2;2;' + (i >> 8) + ';' + (i & 255) + 'mx{E}[K'); for (const [x, f] of [[0, 0x1010000 | i], [5, -1]]) {{ const s = m.styles[m.rows[m.cursor().y].st[x]]; if (s.fg !== f || s.bg !== (0x1020000 | i)) bad.push(i); }} m.feed('\\r\\n'); }} return bad.slice(0, 3); }})()"), [])
    # ---- the second screen, the cursor, the answers
    eq('?1049: the second screen is empty, on the way back all is as it was',
       j(pg, f"(() => {{ const m = mk('one\\r\\ntwo'); m.feed('{E}[?1049h'); const a = [m.alt, show(m)]; m.feed('{E}[Hvim\\r\\n\\n\\n\\n\\n'); const b = m.hist.length; m.feed('{E}[?1049l'); return [a, b, m.alt, show(m), pos(m)]; }})()"),
       [[True, ['', '', '', '']], 0, False, ['one', 'two', '', ''], [3, 1]])
    eq('?1049 twice in and out: no harm', j(pg, f"(() => {{ const m = mk('one{E}[?1049h{E}[Hx{E}[?1049hy{E}[?1049l{E}[?1049l!'); return [m.alt, show(m)]; }})()"), [False, ['one!', '', '', '']])
    eq('?25', j(pg, f"(() => {{ const m = mk('a'), r = [m.cursor().on]; m.feed('{E}[?25l'); r.push(m.cursor().on); m.feed('{E}[?25h'); r.push(m.cursor().on); return r; }})()"), [True, False, True])
    for name, s, want in [
        ('6n', f'ab\r\nc{E}[6n', f'{E}[2;2R'), ('6n on a full row', f'0123456789{E}[6n', f'{E}[1;10R'), ('5n', f'{E}[5n', f'{E}[0n'), ('c', f'{E}[c{E}[0c', f'{E}[?1;2c' * 2), ('>c', f'{E}[>c', f'{E}[>0;277;0c'),
        ('OSC 10', f'{E}]10;?\x07', f'{E}]10;rgb:6f6f/9292/7272\x07'), ('OSC 11 ends as it was asked', f'{E}]11;?{E}\\', f'{E}]11;rgb:0b0b/1111/0d0d{E}\\'), ('OSC 10 that sets says nothing', f'{E}]10;#fff\x07', ''), ('plain output says nothing', 'abc\r\n', ''),
    ]: eq('answer: ' + name, j(pg, "s => mk(s).out", s), want)

    # ---- rows that went up, the limit, what has changed
    eq('rows go up into the past, the limit holds, base counts the dropped', j(pg, "(() => { const m = mk(Array.from({length: 30}, (_, i) => i).join('\\r\\n'), 10, 4, {limit: 20}); return [m.hist.length, m.text(m.hist[0]), m.text(m.hist[19]), m.base]; })()"), [20, '6', '25', 6])
    eq('the default limit is 1500', j(pg, "(() => { const m = mk('x\\r\\n'.repeat(1600)); return m.hist.length; })()"), 1500)
    eq('a row is the same object after it went up', j(pg, "(() => { const m = mk('a\\r\\nb'), r = m.rows[0]; m.feed('\\n\\n\\n'); return m.hist[0] === r; })()"), True)
    eq('ED 2 sends the text up, ED 3 drops the past', j(pg, f"(() => {{ const m = mk('a\\r\\nb{E}[2J'), n = m.hist.map(m.text), f = m.full; m.feed('{E}[3J'); return [n, f, m.hist.length, m.base]; }})()"), [['a', 'b'], True, 0, 2])
    eq('a wrapped row is marked as a continuation, a new line is not', j(pg, "mk('0123456789AB\\r\\nC').rows.map(r => r.cont)"), [False, True, False, False])
    eq("the prompt after zsh's % is a line of its own", j(pg, f"mk('abc%         \\r \\r{E}[J$ ').rows.map(r => r.cont)"), [False] * 4)
    eq('a rewritten row is marked, a plain one is not', j(pg, f"mk('50%\\r{E}[2K99%\\r\\nplain\\r\\nab\\rc').rows.map(r => r.over)"), [True, False, True, False])
    eq('take: everything once, then only what changed',
       j(pg, f"(() => {{ const m = mk('a\\r\\nb'), n = () => {{ const t = m.take(); return [t.changed.map(m.text), t.moved]; }}, r = [n(), n()]; m.feed('{E}[1;5Hx{E}[31m'); r.push(n()); m.feed('{E}[3;3H'); r.push(n()); m.feed('{E}[4;1Hz\\r\\nq'); r.push(n()); return r; }})()"),
       [[['a', 'b', '', ''], True], [[], False], [['a   x'], False], [[], False], [['z', 'q'], True]])
    eq('take: a row that changed and went up is there too', j(pg, "(() => { const m = mk('a'); m.take(); m.feed('b\\r\\nc\\r\\n\\n\\n'); const t = m.take(); return [t.changed.includes(m.hist[0]), m.text(m.hist[0]), m.hist.length]; })()"), [True, 'ab', 1])
    eq('take: back from the second screen the rows are not repainted, only moved', j(pg, f"(() => {{ const m = mk('a'); m.take(); m.feed('{E}[?1049hv{E}[?1049l'); const t = m.take(); return [t.changed.length, t.moved]; }})()"), [0, True])

    # ---- the size
    eq('narrower: nothing is lost until the row is written; wider: the row goes on',
       j(pg, f"(() => {{ const m = mk('0123456789\\r\\nabcdefgh'); m.resize(5, 4); const a = show(m), p = pos(m); m.feed('{E}[HX'); const b = show(m); m.resize(12, 4); m.feed('{E}[1;11HYZ'); return [a, p, b, show(m)]; }})()"),
       [['0123456789', 'abcdefgh', '', ''], [4, 1], ['X1234', 'abcdefgh', '', ''], ['X1234     YZ', 'abcdefgh', '', '']])
    eq('lower: empty rows go first, then the top ones go up', j(pg, "(() => { const m = mk('a\\r\\nb\\r\\nc'); m.resize(10, 3); const a = [show(m), m.hist.length, pos(m)]; m.resize(10, 2); const b = [show(m), m.hist.map(m.text), pos(m)]; m.resize(10, 4); return [a, b, show(m)]; })()"),
       [[['a', 'b', 'c'], 0, [1, 2]], [['b', 'c'], ['a'], [1, 1]], ['b', 'c', '', '']])
    eq('a new size under the second screen: the first one follows', j(pg, f"(() => {{ const m = mk('a\\r\\nb\\r\\nc{E}[?1049h{E}[Hvim'); m.resize(8, 2); const a = show(m); m.feed('{E}[?1049l!'); return [a, m.hist.map(m.text), show(m), pos(m)]; }})()"), [['vim', ''], ['a'], ['b', 'c!'], [2, 1]])

    eq('and its cursor stays on its text', j(pg, f"(() => {{ const m = mk('a\\r\\nb\\r\\nc\\r\\nd{E}[A{E}[?1049h'); m.resize(10, 3); m.feed('{E}[?1049l!'); return show(m); }})()"), ['b', 'c!', 'd'])

    # ---- the region and the past; the modes that the keys and the view read
    past = lambda s: j(pg, "s => { const m = mk(s); return [m.hist.map(m.text), show(m), m.rows.map(r => r.cont)]; }", s)
    eq('the region and the past: rows go up from its top when that is the top of the screen', past(f'{S4}{E}[1;3r{E}[3;1H\n\nX'), [['a', 'b'], ['c', '', 'X', 'd'], [False] * 4])
    eq('and never from a region lower down', past(f'{S4}{E}[2;4r{E}[4;1H\n\nX')[:2], [[], ['a', 'd', '', 'X']])
    eq('nor on the second screen', j(pg, f"(() => {{ const m = mk('{E}[?1049h1\\r\\n2\\r\\n3\\r\\n4\\r\\n5{E}[1;3r{E}[3;1H\\n\\n{E}[2S'); return [m.hist.length, show(m)]; }})()"), [0, ['', '', '', '5']])
    eq('SU sends rows into the past', past(f'{S4}{E}[2S')[0], ['a', 'b'])
    eq('a wrapped line cut by the region is no longer one', past(f'0123456789AB\r\nc\r\nd{E}[2;4r{E}[4;1H\n')[2], [False] * 4)
    eq('a scroll in the region moves the rows themselves, only the new one is drawn', j(pg, f"(() => {{ const m = mk('a\\r\\nb\\r\\nc\\r\\nd{E}[2;3r{E}[3;1H'), c = m.rows[2], d = m.rows[3]; m.take(); m.feed('\\n'); const t = m.take(); return [m.rows[1] === c, m.rows[3] === d, t.changed.length, t.moved]; }})()"), [True, True, 1, True])
    eq('a new size and another screen: the region is the whole screen', j(pg, f"(() => {{ const a = mk('{E}[2;3r'), b = mk('{E}[2;3r{E}[?1049h'), out = []; a.resize(10, 5); for (const m of [a, b]) {{ m.feed('{E}[Ha\\r\\nb\\r\\nc\\r\\nd{E}[9B\\nX'); out.push(show(m)); }} return out; }})()"), [['b', 'c', 'd', '', ' X'], ['b', 'c', 'd', ' X']])
    eq('6n with ?6 counts from the region', j(pg, "s => mk(s).out", f'{E}[2;3r{E}[?6h{E}[2;4H{E}[6n'), f'{E}[2;4R')
    eq('?2026$p: the program learns that whole frames are known', j(pg, "s => mk(s).out", f'{E}[?2026$p{E}[?2026h{E}[?2026$p'), f'{E}[?2026;2$y{E}[?2026;1$y')
    MODES = "s => { const m = mk(s); return [m.app, m.keypad, m.focus, m.shape]; }"
    for name, s, want in [
        ('at the start', '', [False, False, False, 0]), ('on', f'{E}[?1h{E}={E}[?1004h{E}[5 q', [True, True, True, 5]), ('off', f'{E}[?1;1004h{E}={E}[5 q{E}[?1l{E}>{E}[?1004l{E}[ q', [False, False, False, 0]),
        ('all by themselves after ESC[!p', f'{E}[?1;1004h{E}={E}[4 q{E}[!p', [False, False, False, 0]), ('and after ESC c', f'{E}[?1;1004h{E}={E}[4 q{E}c', [False, False, False, 0]), ('an unknown shape is not taken', f'{E}[3 q{E}[9 q', [False, False, False, 3]),
    ]: eq('modes: ' + name, j(pg, MODES, s), want)
    eq('ESC[!p: what a killed program left is put right, the stops of tabs(1) stay', scr(f'{E}[4G{E}H{E}[2;3r{E}[?6h{E}(0{E}[!p{E}[H\tq{E}[4;1H\nX'), [['', '', '', 'X'], [1, 3]])
    eq('ESC c: the region, the lines and the stops too', scr(f'{E}[4G{E}H{E}[2;3r{E}[?6h{E})0\x0e{E}c\tq'), [['        q', '', '', ''], [9, 0]])

    # ---- ?2026: a frame is given whole; the time is ours here
    SYNC = """([steps]) => { const real = performance.now; let now = 1000; performance.now = () => now; try { const m = mk('a'), out = []; m.take();
      for (const s of steps) { if (typeof s === 'number') now += s; else m.feed(s); const h = !!m.held && m.held(), t = m.take(); out.push([h, t.changed.map(m.text), t.moved]); } return out; } finally { performance.now = real; } }"""
    eq('?2026: nothing is given till the frame ends, then all at once', j(pg, SYNC, [[f'{E}[?2026h{E}[2;1Hb', '\r\nc\r\nd\r\ne', f'{E}[?2026l']]), [[True, [], False], [True, [], False], [False, ['a', 'b', 'c', 'd', 'e'][1:], True]])
    eq('?2026: a program that hangs does not freeze the screen', j(pg, SYNC, [[f'{E}[?2026hb', 100, 100, 'c']]), [[True, [], False], [True, [], False], [False, ['ab'], False], [False, ['abc'], False]])
    eq('?2026: frame after frame with no gap: the screen is drawn all the same', j(pg, SYNC, [[f'{E}[?2026hb', 100, f'{E}[?2026l{E}[?2026hc', 60]]), [[True, [], False], [True, [], False], [True, [], False], [False, ['abc'], False]])
    eq('?2026: ESC[!p ends it', j(pg, SYNC, [[f'{E}[?2026hb', f'{E}[!p']]), [[True, [], False], [False, ['ab'], False]])

    # ---- shifts next to wide characters, and what the review found
    CELLS = "([s, c]) => { const r = mk(s, c).rows[0]; return [r.ch, r.end, r.over]; }"
    for name, s, c, want in [
        ('DCH moves a wide one from the edge whole', f'abcd中{E}[1G{E}[1P', 6, [['b', 'c', 'd', '中', '', ' '], 5, True]),
        ('DCH 2 keeps what stood after a wide one', f'abcdefg中Z{E}[1G{E}[2P', 10, [['c', 'd', 'e', 'f', 'g', '中', '', 'Z', ' ', ' '], 8, True]),
        ('DCH takes half of a wide one', f'中bcd{E}[1G{E}[1P', 6, [[' ', 'b', 'c', 'd', ' ', ' '], 4, True]),
        ('ICH moves a wide one to the edge whole', f'ab中{E}[1G{E}[2@', 6, [[' ', ' ', 'a', 'b', '中', ''], 6, True]),
        ('ICH pushes half of a wide one out', f'abc中d{E}[1G{E}[2@', 6, [[' ', ' ', 'a', 'b', 'c', ' '], 6, True]),
        ('ICH in the last column', f'abcd中{E}[6G{E}[1@', 6, [['a', 'b', 'c', 'd', ' ', ' '], 5, True]),
    ]: eq(name, j(pg, CELLS, [s, c]), want)
    eq('DCH: the cells that came in keep the background only', style(f'abc{E}[1;31;42m{E}[1G{E}[P', 0, 9), [-1, 2, 0])
    eq('ED 3 on the second screen leaves the past of the first', j(pg, f"(() => {{ const m = mk('1\\r\\n2\\r\\n3\\r\\n4\\r\\n5\\r\\n6{E}[?1049h{E}[3J{E}[?1049l'); return [m.hist.map(m.text), m.base]; }})()"), [['1', '2'], 0])
    eq('narrower: the cursor is in the last column, the next character does not wrap', j(pg, "(() => { const m = mk('01234567'); m.resize(5, 4); m.feed('X'); return show(m); })()"), ['0123X', '', '', ''])
    eq('narrower under the second screen: the same on the way back', j(pg, f"(() => {{ const m = mk('01234567{E}[?1049h'); m.resize(5, 4); m.feed('{E}[?1049lX'); return show(m); }})()"), ['0123X', '', '', ''])
    KEEP = "(() => { const out = []; for (const [s, k, n] of [['0123456789\\r\\nab\\x1b7\\r\\n$ ', 2, 4], ['0123456789\\r\\nab\\x1b7\\r\\n$ ', 2, 3], ['01234567\\x1b789\\r\\n$ ', 1, 4], ['0123456789\\r\\n$ \\x1b7', 1, 4]]) { const m = mk(s); m.resize(5, n, m.rows[k]); m.feed('\\x1b8X'); out.push(show(m)); } return out; })()"
    eq('old lines wrap again: the cursor kept by DECSC stays on its text', j(pg, KEEP), [['01234', '56789', 'abX', '$'], ['56789', 'abX', '$'], ['01234', '567X9', '$', ''], ['01234', '56789', '$ X', '']])
    eq('lower only: a full row still waits to wrap', j(pg, "(() => { const m = mk('0123456789'); m.resize(10, 3); m.feed('X'); return show(m); })()"), ['0123456789', 'X', ''])
    eq('a wide one that wraps does not mark the rows as rewritten', j(pg, "mk('012345678漢').rows.map(r => r.over)"), [False] * 4)

    # ---- the mouse: the last mode set is the one, any of them off is off (as xterm); ?1006 is only the coding
    MOUSE = "s => { const m = mk(s); return [m.mouse, m.sgr]; }"
    for name, s, want in [('nobody asked', 'a', [0, False]), ('?1000', f'{E}[?1000h', [1000, False]), ('?1002 and ?1006 in one', f'{E}[?1002;1006h', [1002, True]), ('?1003 after ?1000', f'{E}[?1000h{E}[?1003h', [1003, False]),
        ('off', f'{E}[?1000h{E}[?1002h{E}[?1006h{E}[?1000l', [0, True]), ('?1006 off', f'{E}[?1002;1006h{E}[?1006l', [1002, False]), ('the second screen does not matter', f'{E}[?1049h{E}[?1002h{E}[?1049l', [1002, False]),
        ('ESC[!p', f'{E}[?1003;1006h{E}[!p', [0, False]), ('ESC c', f'{E}[?1003;1006h{E}c', [0, False])]: eq(f'the mouse: {name}', j(pg, MOUSE, s), want)

    # ---- the main property
    CUTS = """([s, c, r]) => { const b = enc(s), whole = termScreen(c, r), a = whole.feed(b), want = dump(whole) + a, bad = [];
      for (let i = 0; i <= b.length; i++) { const m = termScreen(c, r), o = m.feed(b.subarray(0, i)) + m.feed(b.subarray(i)); if (dump(m) + o !== want) bad.push('byte ' + i); }
      for (let i = 0; i <= s.length; i++) { const m = termScreen(c, r), o = m.feed(s.slice(0, i)) + m.feed(s.slice(i)); if (dump(m) + o !== want) bad.push('char ' + i); }
      const one = termScreen(c, r); let o = ''; for (const x of b) o += one.feed(Uint8Array.of(x)); if (dump(one) + o !== want) bad.push('one by one'); return bad; }"""
    for name, s in STREAMS.items():
        for c, r in ((40, 5), (13, 3)):
            bad = j(pg, CUTS, [s, c, r]); check(f'cut anywhere: {name}, {c}×{r}', bad == [], bad[:6])
    # records of real programs (fixtures/term/record.py): the screen at every step against what vim itself says, and against the lines of the file for less
    HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures/term')
    PLAY = """([d, marks]) => { const b = b64(d), m = termScreen(80, 24), out = []; let at = 0; for (const k of marks) { m.feed(b.subarray(at, at = k.at)); const s = show(m), c = pos(m), bad = s.map((t, i) => [i, t, k.rows[i]]).filter(q => q[1] !== q[2]); out.push(bad.length || c + '' !== k.cur + '' ? [c, k.cur, bad.slice(0, 2)] : 0); } m.feed(b.subarray(at)); return [out, m.alt, m.app, m.keypad, m.focus, m.hist.length]; }"""
    SOME = """d => { const b = b64(d), whole = termScreen(80, 24), a = whole.feed(b), want = dump(whole) + a, bad = []; const mid = b.length >> 1, half = termScreen(80, 24); half.feed(b.subarray(0, mid)); const there = dump(half);
      for (let i = 0; i <= b.length; i += 7) { const m = termScreen(80, 24), o = m.feed(b.subarray(0, i)); let p = o; if (i < mid) { p += m.feed(b.subarray(i, mid)); if (dump(m) !== there) bad.push('half ' + i); p += m.feed(b.subarray(mid)); } else p += m.feed(b.subarray(i)); if (dump(m) + p !== want) bad.push(i); } return bad; }"""
    for name in ('vim', 'less'):
        with open(f'{HERE}/{name}.bin', 'rb') as f: d = base64.b64encode(f.read()).decode()
        with open(f'{HERE}/{name}.json') as f: marks = json.load(f)
        got = j(pg, PLAY, [d, marks]); bad = [(i, b) for i, b in enumerate(got[0]) if b]
        check(f'{name}, recorded: the screen and the cursor at each of {len(marks)} steps', not bad, (len(bad), bad[:2])); eq(f'{name}, recorded: after it all modes are off and the past is empty', got[1:], [False, False, False, False, 0])
        bad = j(pg, SOME, d); check(f'{name}, recorded: cut at every 7th byte', bad == [], bad[:6])
    eq('prompt: the rows', scr(STREAMS['prompt'], 40, 5)[0], ['', 'проект on \ue0a0 main [!?]', '❯ git status', '', ''])
    eq('progress: the rows', scr('$ npm i\r\n' + STREAMS['progress'], 40, 5)[0], ['added 12 packages', '✔ готово', '', '', ''])
    eq('less: the rows after it', scr(STREAMS['alt'], 40, 5)[0], ['до', 'после', '', '', ''])
    eq('vim: the rows', scr(STREAMS['vim'], 40, 5)[0], ['  1 конст 😀 = 漢字;', '', 'ab', '', ''])

    # ---- rubbish and the price
    eq('rubbish does not break it: after a reset it draws', j(pg, """(() => { let x = 7; const rnd = n => (x = x * 1103515245 + 12345 & 0x7fffffff) >> 8 & n - 1, bits = ['\\x1b[', '\\x1b', ';', '9', '?', '\\x1b]', 'S', 'T', 'r', 'b', '\\x1bM', '\\x1b[?6h', '\\x1b[2;3r', 'H', 'J', 'K', 'L', 'M', '@', 'P', 'X', 'm', '漢', '\\u0301', '\\ud83d', '\\n', '\\r', '\\t', '\\b', 'h', 'l', '1049', '7'];
      const m = termScreen(9, 3); for (let i = 0; i < 20000; i++) { m.feed(bits[rnd(64) % bits.length]); if (rnd(256) === 0) m.resize(2 + rnd(16), 1 + rnd(8)); const c = m.cursor(); if (c.x < 0 || c.x >= m.cols || c.y < 0 || c.y >= m.rows.length || m.rows.some(r => r.ch.length < m.cols || r.ch.length !== r.st.length || r.ch[0] === '')) return 'broken at ' + i; }
      m.resize(9, 3); m.feed('\\x18\\x1bcok'); return show(m); })()"""), ['ok', '', ''])
    ms = j(pg, f"(() => {{ const s = '{E}[32m+  const a = 1;{E}[0m обычная строка вывода {E}[1mbold{E}[m\\r\\n'.repeat(16000), m = termScreen(100, 40), t = performance.now(); for (let i = 0; i < s.length; i += 16384) m.feed(s.slice(i, i + 16384)); return performance.now() - t; }})()")
    check('about 1 MB of coloured lines: under a second', ms < 1000, f'{ms:.0f} ms')
    ms = j(pg, f"(() => {{ const s = '  const a = 1; обычная строка вывода\\r\\n'.repeat(20000), m = termScreen(100, 40), t = performance.now(); m.feed('{E}[?1049h{E}[2;39r{E}[39;1H'); for (let i = 0; i < s.length; i += 16384) m.feed(s.slice(i, i + 16384)); return performance.now() - t; }})()")
    check('20 000 rows through a region: under a second', ms < 1000, f'{ms:.0f} ms')
    if not os.environ.get('BEACON_QUIET'): print(f'      1 MB: {ms:.0f} ms')
    check('no exceptions', errs == [], errs)
done('term_screen')
