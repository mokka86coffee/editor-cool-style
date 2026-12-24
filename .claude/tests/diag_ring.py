"""web/js/editor/diag-ring.js: the ready pictures of the errors show (the ring, the oval, the wires).
Each is drawn once: the second call gives the same object and makes no element, and nothing runs afterwards.
The test puts the script in itself when the page does not load it."""
import os, time
from beacon_test import *

JS = os.path.join(REPO, 'web/js/editor/diag-ring.js')
WRAP = """() => { window.__raf = 0; window.__els = []; window.__made = 0; window.__mut = 0; window.__timers = 0;
  const mine = () => /diag-ring/.test(new Error().stack);
  for (const [k, n] of [['requestAnimationFrame', '__raf'], ['setTimeout', '__timers'], ['setInterval', '__timers']]) { const f = window[k]; window[k] = function (...a) { if (mine()) window[n]++; return f.apply(window, a); }; }
  const c = document.createElement; document.createElement = function (...a) { const e = c.apply(document, a); if (mine()) { __made++; __els.push(e); } return e; }; }"""
CALLS = """() => { const R = { x: 200, y: 153, r: 52 }, it = [{ x: 480, y: 500, sev: 'error', p: { x: 34, y: 257 } }, { x: 470, y: 153, sev: 'warn' }];
  return { ring: dgRingArt('error'), oval: dgOvalArt(90, 'error', true), wires: dgWiresArt(it, R, 380) }; }"""
INK = """async src => { const i = new Image(); i.src = src; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
  const x = c.getContext('2d'); x.drawImage(i, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data, W = c.width; let n = 0, edge = 0;
  for (let k = 3; k < d.length; k += 4) if (d[k] > 8) { n++; const p = k >> 2, px = p % W, py = p / W | 0; if (!px || !py || px === W - 1 || py === c.height - 1) edge++; }
  return { w: c.width, h: c.height, n, edge }; }"""

srv = start(build(), project({'a.ts': 'const a = 1;\n'}), cwd=REPO)
try:
    with browser() as br:
        pg = page(br, srv.url); ready(pg); pg.evaluate(WRAP)
        if os.path.exists(JS) and pg.evaluate("() => typeof dgRingArt !== 'function'"): pg.add_script_tag(path=JS)
        have = pg.evaluate("() => ['dgRingArt', 'dgOvalArt', 'dgWiresArt'].filter(n => typeof window[n] !== 'function')")
        if check('the three functions are there', not have, have):
            ms = pg.evaluate("() => { const t = performance.now(); dgRingArt('error'); return performance.now() - t; }")
            check('the first ring takes under 30 ms', ms < 30, round(ms, 1))
            pg.evaluate("() => { document.body.insertAdjacentHTML('beforeend', '<div id=dgT style=\"position:fixed;inset:0;pointer-events:none\"></div>'); }")
            k = pg.evaluate("() => Math.min(devicePixelRatio || 1, 2)")
            r = pg.evaluate(CALLS)
            for n in 'ab':
                i = pg.evaluate(INK, r['ring'][n]); check(f'ring layer {n}: 136 px, drawn, not cut at the edge', i['w'] == i['h'] == round(136 * k) and i['n'] > 500 and not i['edge'], i)
            check('the two layers differ', r['ring']['a'] != r['ring']['b'])
            check('three colours, three pictures', pg.evaluate("() => new Set(['error', 'warn', 'ok'].map(s => dgRingArt(s).a)).size") == 3)
            o = r['oval']; i = pg.evaluate(INK, o['src'])
            check('the oval is wider than its word, of the size it names, drawn, not cut', o['w'] > 90 + 38 and i['w'] == round(o['w'] * k) and i['h'] == round(o['h'] * k) and i['n'] > 300 and not i['edge'], [o['w'], o['h'], i])
            w = pg.evaluate("h => { dgT.innerHTML = h; const p = [...dgT.querySelectorAll('path')]; return { n: p.length, len: p.map(x => Math.round(x.getTotalLength())), bad: /NaN|undefined/.test(h) }; }", r['wires']['html'])
            check('the wires: 3 per error and one branch to the phrase, none empty', w['n'] == 7 and min(w['len']) > 100 and not w['bad'], w)
            check('the path data of the wires is given by error', [len(x) for x in r['wires']['d']] == [3, 3], r['wires']['d'])
            made = pg.evaluate("() => __made")
            check('the same data: the same objects, no new element', pg.evaluate("() => { const f = " + CALLS + ", a = f(), b = f(); return a.ring === b.ring && a.oval === b.oval && a.wires === b.wires; }") and pg.evaluate("() => __made") == made, made)
            check('its canvases never enter the page', made > 0 and pg.evaluate("() => __els.every(e => !e.isConnected)"), made)
            d = pg.evaluate("""() => { const was = Object.getOwnPropertyDescriptor(window, 'devicePixelRatio'), to = v => Object.defineProperty(window, 'devicePixelRatio', { value: v, configurable: true });
              const f = () => [dgRingArt('error'), dgOvalArt(90, 'error', true)], now = f(); to((devicePixelRatio || 1) >= 2 ? 1 : 2); const other = f(); Object.defineProperty(window, 'devicePixelRatio', was);
              const back = f(); return now.map((o, i) => [o !== other[i], o === back[i]]); }""")
            check('another pixel density: another ring and oval; back again: the old ones', d == [[True, True]] * 2, d)
            made = pg.evaluate("() => __made")
            pg.evaluate("() => new MutationObserver(l => { __mut += l.length; }).observe(dgT, { subtree: true, childList: true, attributes: true, characterData: true })")
            time.sleep(2); c = pg.evaluate("() => [__raf, __timers, __mut, __made]")
            check('2 s later: 0 frames asked, 0 timers, 0 writes', c == [0, 0, 0, made], c)
finally: stop(srv)
done('diag_ring')
