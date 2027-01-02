# D518: in «камин» the state («сохранён») stands left of «стр N · кол M» with the same gap however long the latter is; both on one baseline.
#   python3 .claude/tests/kamin_pos.py
from beacon_test import *
L, D, OLD = 'светлая камин', 'тёмная камин', None
GAP = 29.75   # «стр 1 · кол 1» before the fix, measured
SRC = ''.join(f'const name{i:04d} = value{i:04d}; // ' + 'x' * 110 + '\n' for i in range(1, 1201))
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
M = """() => { const base = e => { const s = document.createElement('i'); s.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline'; e.appendChild(s); const y = s.getBoundingClientRect().top; s.remove(); return y; };
  const t = document.getElementById('tagS'), p = document.getElementById('pos'), r = document.createRange(); r.selectNodeContents(t); const a = r.getBoundingClientRect(), b = p.getBoundingClientRect();
  return { gap: +(b.left - a.right).toFixed(2), dy: +(base(t) - base(p)).toFixed(2), pos: p.textContent, state: t.textContent, x: [a.left, a.right, b.left, b.right] }; }"""
ERR = "l => { cur.dg = { text: ta.value, mtime: 0, ts: l.map(line => ({ line, col: 17, endLine: line, endCol: 25, sev: 'error', code: '2304', msg: 'x' })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
HIT = """() => { const r = e => e.getBoundingClientRect(), a = r(document.getElementById('tagS'));
  return [...document.querySelectorAll('#strip > *, #kmErr, #kmGa > *')].filter(e => { const b = r(e); return b.width && getComputedStyle(e).visibility !== 'hidden' && a.x < b.right && b.x < a.right && a.y < b.bottom && b.y < a.bottom; }).map(e => e.id || e.className); }"""
PLACES = [(1, 1), (99, 22), (100, 22), (284, 22), (1150, 120)]
def go(pg, ln, col):
    ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{ln - 1}] + {col - 1}, starts[{ln - 1}] + {col - 1}))"); wait(pg, f"$('pos').textContent === 'стр {ln} · кол {col}'", 'caret'); time.sleep(.1)
with browser() as br:
    srv = start(build(), project({'a.ts': SRC}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, "localStorage.setItem('beacon-sidepin', '0');"); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.ts')
    for n in (L, D):
        ev(pg, ON(n)); waits(pg, "document.documentElement.classList.contains('km-view')", 'the view')
        for W_ in (1440, 1100):
            pg.set_viewport_size({'width': W_, 'height': 900 if W_ == 1440 else 700}); time.sleep(.6)
            for ln, col in PLACES:
                go(pg, ln, col); pg.evaluate(ERR, [3, 90, 300]); time.sleep(.2); h = pg.evaluate(HIT); check(f'«{n}» {W_} стр {ln}: the state lies on nothing', not h, h); m = pg.evaluate(M); check(f'«{n}» {W_} стр {ln} кол {col}: {m["state"]}', abs(m['gap'] - GAP) < .6 and abs(m['dy']) < .6, [m['gap'], m['dy'], m['x']])
        pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)
        go(pg, 284, 22); pg.keyboard.type('y'); waits(pg, "$('tagS').textContent === 'не сохранён'", 'dirty'); m = pg.evaluate(M)
        pg.set_viewport_size({'width': 1100, 'height': 700}); time.sleep(.6); go(pg, 1150, 120); pg.evaluate(ERR, [3, 90, 300]); time.sleep(.2); h = pg.evaluate(HIT); check(f'«{n}» 1100 не сохранён: on nothing', not h, h)
        pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6); go(pg, 284, 22)
        check(f'«{n}» не сохранён', m['state'] == 'не сохранён' and abs(m['gap'] - GAP) < .6 and abs(m['dy']) < .6, [m['state'], m['gap'], m['dy']]); key(pg, 'Meta+z')
    # an old theme, for the report only
    ev(pg, 'setTheme(0)'); time.sleep(.6)
    for ln, col in ((1, 1), (284, 22)):
        go(pg, ln, col); print('old theme', ln, col, pg.evaluate(M), ev(pg, "(r => [r.x, r.y, r.right, r.bottom])($('tag').getBoundingClientRect())"))
    stop(srv)
done()
