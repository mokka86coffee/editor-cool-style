# О6 (D372): the layout of the green line (#wake, js/scene/wake.js) stays inside the line.
#   inside — every layout after a tick of the line is a partial one: its root is #wake, not the page;
#   same   — the boundary changes nothing on the screen: the 26 cells stand where they stand without it, the pixels are the same
#            (idle noise, a phrase flashing up, a phrase standing; three window sizes and densities).
#   python3 .claude/tests/wake_layout.py
import base64, json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

TICKS = """() => { document.body.offsetWidth; performance.mark('wk-a'); for (let i = 0; i < 20; i++) { wakeStep(); wakeEl.offsetWidth; } performance.mark('wk-b'); }"""
# the line alone on the page, with cells of our own: the timer goes on writing into the detached ones
ALONE = """body * { visibility: hidden !important; } #wake, #wake * { visibility: visible !important; transition: none !important; } #wake span { animation-play-state: paused !important; }"""
FILL = """([kind, delay]) => { let s = 7; const G = 'ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄ0123456789:=*+<>', P = 'YOU ARE HERE';
  wakeEl.innerHTML = Array.from({ length: 26 }, (_, i) => { s = s * 1103515245 + 12345 & 0x7fffffff; const g = G[s % G.length], k = i - 5, ch = kind === 'phrase' && k >= 0 && k < P.length ? P[k] : '';
    return ch === ' ' ? '<span> </span>' : ch ? `<span class="${k % 4 === 3 ? 'h' : 'on'}" style="animation-delay:${delay}s">${k % 4 === 3 ? esc(g) : ch}</span>` : `<span class="g">${esc(g)}</span>`; }).join(''); }"""
OFF = '#wake { contain: none !important; width: auto !important; height: auto !important; }'                # as it was before the boundary
CELLS = "() => [...wakeEl.children].map(c => { const r = c.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })"
DIFF = """async ([a, b]) => { const px = async s => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), c = new OffscreenCanvas(i.width, i.height).getContext('2d'); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; };
  const x = await px(a), y = await px(b); let n = x.length === y.length ? 0 : -1, lit = 0; if (!n) for (let i = 0; i < x.length; i += 4) { if (x[i] !== y[i] || x[i + 1] !== y[i + 1] || x[i + 2] !== y[i + 2]) n++; if (x[i + 1] > 60) lit++; } return [n, lit]; }"""

binary = build(); srv = start(binary, project({'a.ts': 'const a = 1;\n'}, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); time.sleep(1)
    br.start_tracing(page=pg, categories=['devtools.timeline', 'blink.user_timing']); pg.evaluate(TICKS); evs = json.loads(br.stop_tracing())['traceEvents']
    at = {e['name']: (e['ts'], e['pid'], e['tid']) for e in evs if e['name'] in ('wk-a', 'wk-b')}; a, b = at['wk-a'], at['wk-b']
    lay = [e['args']['beginData'] for e in evs if e['name'] == 'Layout' and e.get('ph') == 'X' and (e['pid'], e['tid']) == a[1:] and a[0] <= e['ts'] <= b[0]]
    full = [d for d in lay if not d.get('partialLayout')]
    check('20 ticks of the line: there are layouts to look at', len(lay) >= 10, len(lay))
    check('20 ticks of the line: every layout stays inside it', not full, f'{len(full)} of {len(lay)} from the root of the page; {full[:1]}')
    blank = br.new_page(); cdp = pg.context.new_cdp_session(pg)
    for w, h, dpr in ((1440, 900, 1), (1920, 1080, 2), (1100, 760, 1.25)):
        p = pg; resize(p, w, h); cdp.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': dpr, 'mobile': False}); time.sleep(.6)
        p.evaluate("css => { for (const [id, t] of [['wkA', css], ['wkB', '']]) { const s = document.createElement('style'); s.id = id; s.textContent = t; document.head.append(s); } wakeEl.hidden = false; }", ALONE)
        for kind, delay in (('noise', 0), ('phrase', 0), ('phrase', -9)):
            got = []
            p.evaluate(FILL, [kind, delay])
            for css in (OFF, ''):
                p.evaluate("t => { document.getElementById('wkB').textContent = t; wakeEl.hidden = false; }", css); time.sleep(.15); c = p.evaluate(CELLS)
                box = {'x': max(0, c[0][0] - 40), 'y': c[0][1] - 40, 'width': min(w - 1, c[-1][0] + 80) - max(0, c[0][0] - 40), 'height': 110}
                if got: box = got[0][2]
                got.append((c, base64.b64encode(p.screenshot(clip=box)).decode(), box))
            name = f'{w}×{h} @{dpr}, {kind} {delay}'; off = max(abs(x - y) for r, q in zip(got[0][0], got[1][0]) for x, y in zip(r, q))
            check(f'{name}: the 26 cells stand where they stood', len(got[1][0]) == 26 and off < .02, off)
            n, lit = blank.evaluate(DIFF, [got[0][1], got[1][1]]); check(f'{name}: the same pixels', n == 0 and lit > 50, f'differ {n}, lit {lit}')
        p.evaluate("() => ['wkA', 'wkB'].forEach(i => document.getElementById(i).remove())")
    check('no errors on the page', not pg.errs, pg.errs[:3])
stop(srv); done('wake_layout')
