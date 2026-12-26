# The drawing of the terminal's screen (web/js/tools/term-view.js) on the real page: themes, fonts and css are the page's own, the shell is not
# used, the output goes straight into the model. How many rows one change draws, even columns in every font, colours that follow the theme
# without new nodes, the limit of rows, the caret in its cell, a flood, and no geometry read in the frame that draws.
#   python3 .claude/tests/term_view.py        SHOT=<folder>: the pictures view.png (was / is) and view-theme.png
from beacon_test import *

HELP = r"""
window.$$t = s => [...document.querySelectorAll(s)];
window.frames = async (n = 3) => { for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame); };
window.mk = async (c = 60, r = 12, o = {}) => { if (window.v) v.stop(); document.getElementById('tmLog').textContent = ''; window.v = termView(document.getElementById('tmLog'), termScreen(c, r, { limit: 1500 }), o); if (!o.effects) v.fx(false); await frames(); return v; };
window.texts = () => $$t('#tmLog .tl').map(e => e.textContent);
// rows drawn, frame by frame: a new row in the page, or an old one with other contents
window.spy = () => { const per = []; const ob = new MutationObserver(l => { const s = new Set(); for (const x of l) { const e = x.target; if (e.classList && e.classList.contains('v-r')) s.add(e); for (const a of x.addedNodes) if (a.nodeType === 1) { if (a.classList.contains('v-r')) s.add(a); else for (const b of a.querySelectorAll('.v-r')) s.add(b); } } if (s.size) per.push(s.size); }); ob.observe(v.root, { childList: true, subtree: true }); return { per, end() { ob.disconnect(); return per; } }; };
// the left edge of every cell with a character, in cells: [text, column wanted, column got]
window.columns = () => { const x0 = v.root.getBoundingClientRect().left, w = document.querySelector('#term .tp').getBoundingClientRect().width / 100, bad = [];
  $$t('#tmLog .v-r.v-on').forEach((el, y) => { const row = v.m.rows[y], cells = []; for (let i = 0; i < row.ch.length; i++) if (row.ch[i] !== '') cells.push([i, row.ch[i]]);
    const it = document.createTreeWalker(el, 4); let k = 0, n;
    while (n = it.nextNode()) { const fixed = /v-w[12]/.test(n.parentNode.className); let at = 0; while (at < n.data.length) { const [i, ch] = cells[k++], len = fixed ? n.data.length : ch.length, r = document.createRange(); r.setStart(n, at); r.setEnd(n, at + len);
      const left = (fixed ? n.parentNode : r).getBoundingClientRect().left; if (ch.trim() && Math.abs((left - x0) / w - i) > .12) bad.push([ch, i, +((left - x0) / w).toFixed(2)]); at += len; } } });
  return bad; };
"""
E = '\x1b'
TABLE = (f'{E}[34mсборка{E}[0m      README.md   {E}[32mweb{E}[0m\r\nmain.go     {E}[1;36mtests{E}[0m       {E}[3mкурсив{E}[0m x\r\n{E}[32m❯{E}[0m a ✔ b ⠋ c   \ue0a0 main {E}[1mжирный{E}[0m|\r\n'
         '┌────┬────┐ x\r\n│ ab │ вг │ x\r\n└────┴────┘ x\r\n😀 эмодзи  漢字 конец|\r\n12345678901234567890123456789012345678901234567890|')
def main():
    s = start(build(), project(), cwd=REPO)
    with browser() as br:
        pg = page(br, s.url); ready(pg); pg.add_script_tag(content=HELP)
        if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
        j = pg.evaluate; j('tmLive(false)')                                    # the page's own live view goes away: here is only the one under test
        was = j("(() => { const e = tmAdd('x', ''); e.classList.remove('new'); const c = getComputedStyle(e), r = [c.color, c.fontFamily, c.fontSize, c.lineHeight, c.letterSpacing, c.textShadow, e.getBoundingClientRect().height, e.getBoundingClientRect().left]; e.remove(); return r; })()")
        j("mk().then(() => { v.feed('x\\r\\n'); return frames(); })")
        now = j("(() => { const e = document.querySelector('#tmLog .v-r'), c = getComputedStyle(e), b = e.getBoundingClientRect(); return [c.color, c.fontFamily, c.fontSize, c.lineHeight, c.letterSpacing, c.textShadow, b.height, b.left]; })()")
        check('plain output looks as it does now: colour, font, size, spacing, shadow, height, place', was[:6] == now[:6] and abs(was[6] - now[6]) < .1 and abs(was[7] - now[7]) < .1, (was, now))

        # ---- the price
        r = j("(async () => { await mk(); for (let i = 0; i < 300; i++) v.feed('строка ' + i + '\\r\\n'); await frames(8); v.feed('50%'); await frames(); const nodes = $$t('#tmLog .v-r'); let s = spy(); v.feed('\\r\\x1b[32m99%\\x1b[0m'); await frames(4); const one = s.end(); s = spy(); v.feed('\\r\\nещё'); await frames(4); const next = s.end(); return [one, next, nodes.every(e => e.isConnected)]; })()")
        check('one change draws one row; the nodes stay', r == [[1], [1], True], r)
        r = j("(async () => { await mk(); const hits = []; const names = [[Element.prototype, 'getBoundingClientRect'], [Range.prototype, 'getBoundingClientRect']], props = [[Element.prototype, 'scrollHeight'], [Element.prototype, 'clientHeight'], [Element.prototype, 'clientWidth'], [HTMLElement.prototype, 'offsetWidth'], [HTMLElement.prototype, 'offsetHeight'], [HTMLElement.prototype, 'offsetTop']], back = []; const mine = () => { const e = new Error().stack; return /term-view/.test(e) && /at paint|at frame|at draw|at place/.test(e); }; for (const [o, k] of names) { const f = o[k]; o[k] = function () { if (mine()) hits.push(k); return f.call(this); }; back.push(() => { o[k] = f; }); } for (const [o, k] of props) { const d = Object.getOwnPropertyDescriptor(o, k); Object.defineProperty(o, k, { configurable: true, get() { if (mine()) hits.push(k); return d.get.call(this); } }); back.push(() => Object.defineProperty(o, k, d)); } for (let i = 0; i < 60; i++) { v.feed('❯ строка ' + i + '\\r\\n'); if (i % 10 === 0) await frames(1); } await frames(4); back.forEach(f => f()); return hits; })()")
        check('no geometry is read in the frame that draws', r == [], r)
        # own: the longest task of the view itself, a feed or a frame with the layout it causes; not the pauses of the page: in a browser without a GPU
        # the scene lowers its resolution every 5 s at first (the governor in stage.js), one frame of 300-450 ms, terminal or not
        r = j("""(async () => { const R = window.requestAnimationFrame; let own = 0, n = 0; const timed = f => { const t = performance.now(); f(); own = Math.max(own, performance.now() - t); };
          window.requestAnimationFrame = f => R.call(window, f.name === 'frame' && f !== window.frame ? ms => { n++; timed(() => { f(ms); v.root.offsetHeight; }); } : f);
          await mk(60, 20); const s = spy();
          for (let i = 0; i < 2000; i++) { timed(() => v.feed('\\x1b[32m+\\x1b[0m строка потока ' + i + '\\r\\n')); if (i % 100 === 0) await new Promise(r => setTimeout(r, 0)); } await frames(60); window.requestAnimationFrame = R; const per = s.end(), l = $$t('#tmLog .v-r'), x = texts();
          return { max: Math.max(...per), rows: l.length, last: x[x.length - 2], first: x[0], own: Math.round(own), drawn: n, gaps: x.slice(0, -1).some((q, i) => q !== '+ строка потока ' + (i + 2000 - x.length + 1)), bottom: document.getElementById('term').scrollHeight - document.getElementById('term').scrollTop - document.getElementById('term').clientHeight < 2 }; })()""")
        check('a flood of 2000 lines: at most 100 rows and the screen in a frame', r['max'] <= 120, r)
        check('then the page holds 1500 rows, all in order, the end is in sight', r['rows'] == 1500 and r['last'] == '+ строка потока 1999' and not r['gaps'] and r['bottom'], r)
        check('and no task of the view is long meanwhile: under 50 ms', r['own'] < 50 and r['drawn'] > 5, r)
        print('      the longest task of the view', r['own'], 'ms in', r['drawn'], 'frames')
        r = j("(async () => { const b = document.getElementById('term'); b.scrollTop = 200; await frames(); v.feed('новая\\r\\n'.repeat(5)); await frames(6); const a = b.scrollTop; v.bottom(); await frames(); return [a < 400, b.scrollHeight - b.scrollTop - b.clientHeight < 2]; })()")
        check('scrolled back: new output does not pull the reader down; bottom() does', r == [True, True], r)

        # ---- colours
        r = j("""(async () => { await mk(); v.feed('\\x1b[34mсиний\\x1b[0m \\x1b[31mкрасный\\x1b[0m \\x1b[32mзел\\x1b[0m \\x1b[38;5;208m208\\x1b[0m \\x1b[38;2;10;20;30mтёмный\\x1b[0m \\x1b[38;2;10;20;30;48;2;200;200;200mна светлом\\x1b[0m \\x1b[7mинв\\x1b[0m \\x1b[1mж\\x1b[0m \\x1b[2mт\\x1b[0m \\x1b[3mк\\x1b[0m \\x1b[4mп\\x1b[0m'); await frames();
          const e = $$t('#tmLog .v-r span'), col = i => getComputedStyle(e[i]).color, all = $$t('#tmLog *'), t0 = themeI, a = [0, 1, 2].map(col); setTheme(4); await frames(); const b = [0, 1, 2].map(col), all2 = $$t('#tmLog *'); setTheme(t0); await frames();
          const c = getComputedStyle; return { a, b, same: all.length === all2.length && all.every((x, i) => x === all2[i]), n208: col(3), dark: col(4), dark2: col(5), inv: [col(6), c(e[6]).backgroundColor !== 'rgba(0, 0, 0, 0)'], bold: c(e[7]).fontWeight, dim: col(8) !== 'rgb(111, 146, 114)', it: c(e[9]).fontStyle, un: c(e[10]).textDecorationLine }; })()""")
        check('another theme: the blue cell already drawn has another colour, red and green the same, no new nodes', r['a'][0] != r['b'][0] and r['a'][1:] == r['b'][1:] == ['rgb(255, 107, 112)', 'rgb(125, 255, 154)'] and r['same'], r)
        check('256 colours as sent; dark text is lifted unless it has its own background', r['n208'] == 'rgb(255, 135, 0)' and r['dark'] != 'rgb(10, 20, 30)' and r['dark2'] == 'rgb(10, 20, 30)', r)
        check('inverse, bold, dim, italic, underlined', r['inv'] == ['rgb(5, 8, 13)', True] and r['bold'] == '700' and r['dim'] and r['it'] == 'italic' and r['un'] == 'underline', r)

        # ---- columns in every font
        j("(async () => { await mk(60, 12); window.fi0 = fi; })()"); n = j('FONTS.length'); check('ten fonts', n == 10, n)
        for i in range(n):
            bad = j("async ([i, t]) => { setFont(i); await document.fonts.ready; v.clear(); v.feed(t); await frames(4); await document.fonts.ready; await frames(4); return [columns(), $$t('#tmLog .v-r').length]; }", [i, TABLE])
            check(f'even columns: {j(f"FONTS[{i}][0]")}', bad == [[], 8], bad)
        check('the icon of a branch is ⎇, in the model it stays', j("[texts()[2].includes('⎇ main'), v.m.text(v.m.rows[2]).includes('\\ue0a0')]") == [True, True], j('texts()'))
        j('setFont(fi0)'); time.sleep(.2)

        # ---- the caret, the past, the other screen
        r = j("""(async () => { await mk(20, 6); const at = () => { const c = document.querySelector('#term .tc'), b = c.getBoundingClientRect(), o = v.root.getBoundingClientRect(), w = document.querySelector('#term .tp').getBoundingClientRect().width / 100, h = document.querySelector('#tmLog .v-r.v-on').getBoundingClientRect().height, y0 = document.querySelector('#tmLog .v-r.v-on').getBoundingClientRect().top; return [c.hidden, Math.round((b.left - o.left) / w * 10) / 10, Math.round((b.top - y0) / h * 10) / 10, c.textContent]; };
          const out = []; v.feed('abc\\r\\nпривет\\x1b[3D'); await frames(); out.push(at()); v.feed('\\x1b[A'); await frames(); out.push(at()); v.feed('\\x1b[?25l'); await frames(); out.push(at()[0]); v.feed('\\x1b[?25h' + '\\r\\nслово '.repeat(3) + 'длинная строка с переносом через край и ещё раз\\r\\n'.repeat(4)); await frames(); out.push(at()); return out; })()""")
        check('the caret is in its cell, hides with ?25l, and stays right under wrapped lines of the past', r == [[False, 3, 1, 'в'], [False, 3, 0, ' '], True, [False, 0, 5, ' ']], r)
        # the caret on a character (a grey suggestion after the typed text) in both halves of the blink; the contrast of colour 8, on the text and as a background
        j("""() => { window.lum = c => { const x = document.createElement('canvas').getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1); const d = x.getImageData(0, 0, 1, 1).data; return [.2126, .7152, .0722].reduce((s, k, i) => { const q = d[i] / 255; return s + k * (q <= .04045 ? q / 12.92 : ((q + .055) / 1.055) ** 2.4); }, 0); };
          window.contrast = (a, b) => { const p = lum(a) + .05, q = lum(b) + .05; return Math.round(Math.max(p, q) / Math.min(p, q) * 100) / 100; }; }""")
        r = j("""(async () => { const t = document.getElementById('term'), was = t.classList.contains('focus'); t.classList.add('focus'); await mk(20, 4); v.feed('git st\x1b[90matus\x1b[0m\x1b[4D'); await frames(); const e = document.querySelector('#term .tc span'), a = e.getAnimations()[0], out = [e.textContent, !!a];
          for (const at of [100, 700]) { if (a) { a.pause(); a.currentTime = at; } const c = getComputedStyle(e); out.push([c.backgroundColor, contrast(c.backgroundColor, '#05080d'), contrast(c.color, c.backgroundColor)]); } t.classList.toggle('focus', was); return out; })()""")
        check('the caret on a character is a filled block in both halves of the blink, the character in it is dark', r[:2] == ['a', True] and all('rgba' not in b and on > 4.5 and ch > 4.5 for b, on, ch in r[2:]) and r[2][0] != r[3][0], r)
        r = j("""(async () => { await mk(30, 4); v.feed('text \x1b[90mgrey\x1b[0m \x1b[30mblack\x1b[0m \x1b[100mon grey'); await frames(); const t0 = themeI, out = [], q = s => getComputedStyle(document.querySelector('#tmLog ' + s)), n = $$t('#tmLog .v-f8').length;
          for (let i = 0; i < THEMES.length; i++) { setTheme(i); out.push([contrast(q('.v-f8').color, '#05080d'), contrast(q('.v-r').color, '#05080d'), contrast(q('.v-r').color, q('.v-b8').getPropertyValue('--b'))]); } setTheme(t0); await frames(); return [n, out]; })()""")
        check('colour 8 (and black with no background) reads in every theme, dimmer than the text', r[0] == 2 and all(g >= 4 and t / g > 1.25 for g, t, b in r[1]), r)
        r = j("(async () => { await mk(20, 4); v.feed('0123456789'.repeat(5) + '\\r\\nкороткая\\r\\n'); await frames(); const a = texts(); v.feed('a\\r\\nb\\r\\nc\\r\\nd\\r\\n'); await frames(); return [a, texts()]; })()")
        check('a soft wrap is one line, on the screen and in the past', r[0][:2] == ['0123456789' * 5, 'короткая'] and r[1] == ['0123456789' * 5, 'короткая', 'a', 'b', 'c', 'd', ''], r)
        r = j("(async () => { await mk(20, 4); v.feed('до\\r\\nещё'); await frames(); v.feed('\\x1b[?1049h\\x1b[Hvim'); await frames(); const a = texts(); v.feed('\\x1b[?1049l'); await frames(); const b = texts(); v.clear(); await frames(); const c = texts(); v.caret(false); await frames(); return [a, b, c, texts()]; })()")
        check('the second screen replaces the first and gives it back; clear() empties; no caret, no blank row', r == [['vim', '', '', ''], ['до', 'ещё'], [''], []], r)
        r = j("(async () => { await mk(20, 4); v.show(false); v.feed('пока закрыто'); await frames(); const a = texts(); v.show(true); await frames(); return [a, texts()]; })()")
        check('closed: parsed, not drawn; opened: it is there', r[0] in ([], ['']) and r[1] == ['пока закрыто'], r)
        r = j("(async () => { let got = '', n = 0; await mk(20, 4, { answer: s => { got += s; }, parsed: k => { n += k; } }); v.feed('ab\\x1b[6n'); const at = got; await frames(); return [at, n, v.size()]; })()")
        check('the answer comes at once, what is parsed is counted, size() gives the grid', r[0] == '\x1b[1;3R' and r[1] == 6 and r[2]['cols'] >= 20 and r[2]['rows'] >= 4, r)

        # ---- the flash and the decoding
        r = j("""(async () => { await mk(60, 12, { effects: true }); const real = 'итоговая строка вывода команды'; v.feed(real + '\\r\\nприглашение'); const seen = new Set(); let flash = false; for (let i = 0; i < 40; i++) { await frames(1); seen.add(texts()[0]); flash = flash || !!document.querySelector('#tmLog .tl.new'); } const end = texts();
          v.feed('\\r\\n' + 'x строка\\r\\n'.repeat(40)); await frames(2); const flood = $$t('#tmLog .tl.new').length; return [seen.size > 2, flash, end, flood]; })()""")
        check('a finished line is decoded and flashes, the unfinished one is not touched; a big portion is calm', r[0] and r[1] and r[2] == ['итоговая строка вывода команды', 'приглашение'] and r[3] <= 2, r)
        # ---- the review of 2.2
        FLASH = "$$t('#tmLog .tl.new').map(e => e.textContent)"
        r = j("(async () => { await mk(40, 8, { effects: true }); v.caret(false); v.feed('старое\\r\\n'); await frames(); v.feed('\\x1b[H\\x1b[2J'); await frames(); v.feed('обычная строка\\r\\n'); await frames(1); const a = " + FLASH + ".filter(x => x.length === 14); v.feed('\\x1b[H\\x1b[2Jкадр 1\\r\\n'); await frames(2); v.feed('\\x1b[H\\x1b[2Jкадр 2\\r\\n'); await frames(2); return [a.length, " + FLASH + ".filter(x => x.startsWith('к')).length]; })()")
        check('1 after ESC[2J a new line flashes again; a program that clears and redraws does not blink', r == [1, 0], r)
        r = j('''(async () => { const b = document.getElementById('term'), top = () => { const y = b.getBoundingClientRect().top + 40; return $$t('#tmLog .tl').find(e => e.getBoundingClientRect().bottom > y).textContent; };
          await mk(40, 12); for (let i = 0; i < 400; i++) v.feed('строка ' + i + '\\r\\n'); await frames(12); b.scrollTop = 300; await frames(); const was = top(), out = [was];
          for (let i = 0; i < 300; i++) v.feed('поток ' + i + '\\r\\n'); await frames(12); out.push(top());
          for (let i = 0; i < 4000; i++) v.feed('ещё ' + i + '\\r\\n'); await frames(30); out.push(top());
          v.bottom(); await frames(30); out.push(texts().at(-2)); b.scrollTop = 500; await frames(); const w2 = top(); v.feed('\\x1b[?1049hvim'); await frames(4); const alt = texts().includes('vim') && 'vim'; v.feed('\\x1b[?1049l'); await frames(4); return [out.slice(1, 3).every(x => x === was), out[3], alt, w2 === top(), [out, w2, top()]]; })()''')
        check('2 scrolled back: the same line stays in sight in any flood and after a full-screen program; the end is there when asked for', r[:4] == [True, 'ещё 3999', 'vim', True], r)
        r = j('''(async () => { let n = 0; await mk(40, 8, { parsed: k => { n += k; } }); const d = Object.getOwnPropertyDescriptor(Document.prototype, 'hidden'); Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
          const T = window.setTimeout; window.setTimeout = () => 0; const s = 'скрытая вкладка\\r\\n'.repeat(1000); for (let i = 0; i < 30; i++) v.feed(s); const at = n; const drawn = $$t('#tmLog .v-r').length; window.setTimeout = T; delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); await frames(4); return [at === 30 * s.length, drawn < 3, texts().length > 5]; })()''')
        check('3 a hidden tab parses at once, without timers and without drawing; shown again, it is drawn', r == [True, True, True], r)
        r = j("(async () => { await mk(40, 10, { effects: true }); v.feed('один один\\r\\nдва два\\r\\nтри три\\r\\n'); await frames(30); $$t('.tl.new').forEach(e => e.classList.remove('new')); v.feed('\\x1b[2A\\x1b[J'); await frames(4); const cut = texts().length; v.feed('два два\\r\\nтри три\\r\\n'); const seen = new Set(); for (let i = 0; i < 6; i++) { await frames(1); seen.add(texts()[1]); } return [cut, " + FLASH + ".length, [...seen]]; })()")
        check('4 rows cut off by ESC[J and written again: no second flash, no second decoding', r == [2, 0, ['два два']], r)
        r = j('''(async () => { let n = 0; await mk(20, 6, { parsed: k => { n += k; } }); const s = 'много\\r\\n'.repeat(60000) + '\\x1b[?7l\\x1b[3'; v.feed(s); v.clear(); v.feed('1mab\\x1b[m' + 'c'.repeat(40)); await frames(6); return [n === s.length + 47, texts()]; })()''')
        check('6 clear(): what waited is parsed first, its modes and a sequence cut in two are not lost', r == [True, ['ab' + 'c' * 18]], r)
        r = j('''(async () => { await mk(20, 6); v.caret(false); v.feed('50%\\r'); v.line('заметка', true); v.feed('\\x1b[?1049h\\x1b[31mвнутри'); v.line(null, true); v.feed('обычный'); await frames(); return [texts(), $$t('#tmLog .v-f1').length, v.m.alt]; })()''')
        check('a line of the page stands on a row of its own and puts the modes right', r == [['50%', 'заметка', 'обычный'], 0, False], r)
        # ---- the review of 2.3
        r = j("""(async () => { const b = document.getElementById('term'), real = 'строка, которую застали на середине расшифровки'; await mk(60, 12, { effects: true }); v.caret(false); for (let i = 0; i < 1700; i++) v.feed('строка ' + i + '\\r\\n'); await frames(60);
          v.feed(real + '\\r\\n'); await frames(1); const mid = !texts().includes(real); b.scrollTop = 300; v.feed('ещё\\r\\n'.repeat(5)); await frames(30); const x = texts(); return [mid, x.includes(real), x.includes('ещё')]; })()""")
        check('the reader goes up in the middle of a decoding and the page stands still: the line is whole', r == [True, True, False], r)
        r = j("""(async () => { const b = document.getElementById('term'), out = []; for (const how of ['bottom', 'clear', '']) { await mk(40, 12); for (let i = 0; i < 400; i++) v.feed('строка ' + i + '\\r\\n'); await frames(12); b.scrollTop = 300; await frames();
          v.feed('\\x1b[?1049hvim'); await frames(4); if (how) v[how](); await frames(); v.feed('\\x1b[?1049l'); await frames(6); out.push(b.scrollHeight - b.scrollTop - b.clientHeight < 8); } return out; })()""")
        check('bottom() or clear() on the second screen: after it the end is in sight, not the old place; without them the old place', r == [True, True, False], r)
        # ---- Р41: the fade of the top edge is written when it changes, not on every scroll; Р44: a new line does not walk the whole past
        r = j("""(async () => { const b = document.getElementById('term'); await mk(40, 12); for (let i = 0; i < 400; i++) v.feed('строка ' + i + '\\r\\n'); await frames(12); b.scrollTop = 300; await frames(4);
          let n = 0; const P = CSSStyleDeclaration.prototype, D = DOMTokenList.prototype, set = P.setProperty, tog = D.toggle; P.setProperty = function (k, ...a) { if (k === '--top') n++; return set.call(this, k, ...a); }; D.toggle = function (k, ...a) { if (this === b.classList) n++; return tog.call(this, k, ...a); };
          const mask = () => [getComputedStyle(b).maskImage !== 'none', getComputedStyle(b).getPropertyValue('--top').trim()]; let ev = 0; const on = () => ev++; b.addEventListener('scroll', on);
          for (let i = 0; i < 10; i++) { b.scrollTop = 310 + i * 5; await frames(2); } const still = n, mid = mask(); b.scrollTop = 0; await frames(3); const up = mask(), there = n; b.scrollTop = 200; await frames(3); const back = mask();
          b.removeEventListener('scroll', on); P.setProperty = set; D.toggle = tog; return { ev, still, there, mid, up, back }; })()""")
        check('ten scrolls in the middle write nothing; the mask is on only when something is above', r['ev'] >= 10 and r['still'] == 0 and r['there'] == 1 and r['mid'] == r['back'] == [True, '34px'] and r['up'] == [False, '0px'], r)
        r = j("""(async () => { await mk(60, 20); for (let i = 0; i < 1700; i++) v.feed('строка ' + i + '\\r\\n'); await frames(60); const W = WeakMap.prototype, S = Set.prototype, get = W.get, has = S.has, R = window.requestAnimationFrame; let n = 0, ms = [];
          W.get = function (k) { n++; return get.call(this, k); }; S.has = function (k) { n++; return has.call(this, k); }; v.feed('одна\\r\\n'); await frames(4); W.get = get; S.has = has; const walked = n;
          window.requestAnimationFrame = f => R.call(window, f.name === 'frame' && f !== window.frame ? t => { const a = performance.now(); f(t); ms.push(performance.now() - a); } : f);
          for (let i = 0; i < 60; i++) { v.feed('ещё ' + i + '\\r\\n'); await frames(2); } window.requestAnimationFrame = R; ms.sort((a, b) => a - b); return { walked, rows: $$t('#tmLog .v-r').length, ms: +ms[ms.length >> 1].toFixed(2), last: texts().at(-2) }; })()""")
        check('one line with 1500 rows of the past: the screen is walked, not the past', r['walked'] <= 80 and r['rows'] == 1500 and r['last'] == 'ещё 59', r)
        print('      rows walked for one line', r['walked'], 'the frame', r['ms'], 'ms')
        # any mix of what a program and the panel do: the nodes are always the end of (past + screen) of the model, a soft wrap is one line
        r = j("""(async () => { let seed = 7; const rnd = n => (seed = seed * 48271 % 2147483647) % n, bad = [], b = document.getElementById('term'); await mk(20, 6, { limit: 40, field: document.createElement('i') }); let n = 0, cut = 0;
          const want = () => { const all = v.m.alt ? v.m.rows : v.m.hist.concat(v.m.rows), els = $$t('#tmLog .v-r'); let k = v.m.rows.length; if (!v.m.alt && !v.m.full) while (k && k - 1 > v.m.cursor().y && !v.m.text(v.m.rows[k - 1])) k--;
            const end = all.length - v.m.rows.length + k, l = all.slice(Math.max(0, end - els.length), end), out = []; if (l[0] && l[0].cont) cut++; for (const x of l) { const t = (v.m.rows.includes(x) ? x.ch.slice(0, v.m.cols) : x.ch).join(''); if (x.cont && out.length) out[out.length - 1] += t; else out.push(t); } return out.map(t => t.trimEnd()); };
          const ops = [() => 'строка ' + n + '\\r\\n', () => 'длинная ' + 'абвгд'.repeat(3 + rnd(30)) + n + '\\r\\n', () => ('много ' + n + '\\r\\n').repeat(1 + rnd(60)), () => '\\x1b[2;4r\\x1b[4;1H\\n\\n\\x1b[r\\x1b[6;1H', () => '\\x1b[H\\x1b[2J', () => '\\x1b[3J', () => '\\x1b[2A\\x1b[2L', () => '\\x1b[H\\x1bM\\x1b[6;1H', () => '\\x1b[A\\x1b[J', () => (v.m.alt ? '\\x1b[?1049l' : '\\x1b[?1049h\\x1b[Hокно')];
          for (let i = 0; i < 150; i++) { n++; const k = rnd(13); if (k < 10) v.feed(ops[k]()); else if (k === 10) v.resize(14 + rnd(12), 4 + rnd(5)); else if (k === 11) v.clear(); else v.feed('хвост без конца ' + 'ы'.repeat(rnd(50)));
            v.bottom(); await frames(rnd(2) ? 2 : 5); const a = JSON.stringify(texts().map(t => t.trimEnd())), w = JSON.stringify(want()); if (a !== w) { bad.push([i, k, a, w]); break; } }
          return { bad, cut }; })()""")
        check('150 random steps: the page is the end of the model, line by line', r['bad'] == [] and r['cut'] > 0, r)
        if os.environ.get('SHOT'): shots(pg, j, os.environ['SHOT'])
        # ---- the place: a full terminal ends above the name of the file (or of the project) by the beacon, in both heights of the code area
        j("(async () => { await mk(40, 12); v.feed('строка\\r\\n'.repeat(80)); await frames(6); })()"); got = []
        for w, h in ((1920, 1080), (1440, 900)):
            resize(pg, w, h)
            for name in ('маяк', 'пыль'):
                for i in (0, 1):
                    j("([n, i]) => { setTheme(THEMES.findIndex(t => t[0] === n)); setEdH(i); }", [name, i]); time.sleep(.4)
                    b = j("(() => { const t = document.getElementById('term'), r = t.getBoundingClientRect(); return [r.bottom, document.getElementById('tag').getBoundingClientRect().top, t.scrollHeight > t.clientHeight].map(x => typeof x === 'number' ? Math.round(x) : x); })()")
                    got.append([w, name, j('EDH[edHi]'), *b])
        check('a full terminal ends above the name by the beacon: an old theme and one with its own object, two windows, both heights', len(got) == 8 and all(full and low + 4 <= top for *_, low, top, full in got), got)
        j("setEdH(0); setTheme(0)"); resize(pg, 1440, 900)
        j("v.stop()"); check('stop() leaves nothing', j("$$t('.tv, .tp').length") == 0)
        check('no errors on the page', pg.errs == [], pg.errs)
    done('term_view')

def shots(pg, j, folder):
    pg.keyboard.press('Escape'); open_file(pg, 'app.ts'); time.sleep(.5)
    P, R, G, Y, B, M, C, W, D, X = '\x1b[38;2;79;209;160m', '\x1b[31m', '\x1b[32m', '\x1b[33m', '\x1b[34m', '\x1b[35m', '\x1b[36m', '\x1b[37m', '\x1b[90m', '\x1b[0m'
    out = [f'{P}beacon ❯ {W}git status{X}', 'On branch main', 'Changes to be committed:', f'\t{G}modified:   web/index.html{X}', f'\t{G}new file:   web/js/tools/term-view.js{X}', 'Changes not staged for commit:', f'\t{R}modified:   web/css/terminal.css{X}', f'\t{R}deleted:    старый файл.txt{X}', '',
           f'{P}beacon ❯ {W}ls{X}', f'{B}live{X}        README.md   {B}scene{X}       term.go', f'{B}web{X}         HOTKEYS.md  {G}build.sh{X}    {M}logo.png{X}', f'main.go     go.mod      {C}link{X}        ws.go', '',
           f'{P}beacon ❯ {W}npm test{X}', f'⠋ установка {G}██████████{D}░░░░░░{X} 62% {Y}⚠ 2{X}', f'{G}✔{X} терминал │ {G}12 passed{X} │ {D}0.8s{X}', f'{R}✘{X} рельса   │ {R}1 failed{X}  │ {D}1.2s{X}', f'\x1b[30;42m PASS {X} \x1b[1mтема{X} 🚀 готово 漢字 │', f'{C}main{X} on {M}\ue0a0 main{X} {R}[!?]{X}', f'{G}❯{X} ']
    pg.evaluate("$ => { v.stop(); document.getElementById('tmRow').style.display = 'none'; document.getElementById('term').classList.add('focus'); tmLog.textContent = ''; setTheme(0); setFont(0); }", None)
    def clip(name):
        time.sleep(1.8); b = j("(() => { const b = document.getElementById('term').getBoundingClientRect(); return { x: b.x - 24, y: b.y - 10, width: Math.min(innerWidth - b.x + 24, b.width + 60), height: 380 }; })()"); f = os.path.join(TMP, name); pg.screenshot(path=f, clip=b); return f
    pg.evaluate("l => { for (const t of l) { const p = t.replace(/\\x1b\\[[0-9;]*m/g, '').match(/^(beacon ❯ )(.+)/); if (!p) { tmWrite(t + '\\r\\n'); continue; } const e = tmAdd('', 'cmd'), b = e.appendChild(document.createElement('b')); b.textContent = p[1]; e.append(p[2]); } }", out); a = clip('a.png')
    j("async t => { tmLog.textContent = ''; await mk(48, 24); v.feed(t); await frames(4); }", '\r\n'.join(out)); b = clip('b.png'); print('      size()', j('v.size()'), 'wide', j("document.getElementById('term').scrollWidth - document.getElementById('term').clientWidth"))
    j("setTheme(5)"); c = clip('c.png')
    import base64
    def join(files, dst):
        p2 = pg.context.browser.new_page(viewport={'width': 1700, 'height': 1200}, device_scale_factor=1); im = ''.join(f'<figure><figcaption>{t}</figcaption><img src="data:image/png;base64,{base64.b64encode(open(f, "rb").read()).decode()}"></figure>' for t, f in files)
        p2.set_content('<style>body{margin:0;background:#05080d;color:#8fb59a;font:15px monospace;display:inline-flex;gap:14px;padding:12px}figure{margin:0}figcaption{padding:0 0 8px}img{zoom:1.6;display:block}</style>' + im); p2.locator('body').screenshot(path=dst); p2.close()
    os.makedirs(folder, exist_ok=True); join([('было', a), ('стало', b)], os.path.join(folder, 'view.png')); join([('стало, тема «уголь»', c)], os.path.join(folder, 'view-theme.png'))
main()
