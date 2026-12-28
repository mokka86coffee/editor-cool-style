# Pictures, not checks: the search in a file as «нити» next to the owner's mockup (fixtures/find-mock.html, Alt+2) and «over the code» (Alt+5): the mockup on the left, ours on the right, one scale.
# The same file and query, whole words, the fourth line chosen, the code field at 70%. The mockup fills a screen, ours is a window: the mockup's screen is as wide as ours.
#   python3 .claude/tests/find_look.py [folder] [width of the screen, 1440]
import base64
from beacon_test import *
OUT = sys.argv[1] if len(sys.argv) > 1 else TMP; VW = int(sys.argv[2]) if len(sys.argv) > 2 else 1440
MOCK = os.path.join(REPO, '.claude/tests/fixtures/find-mock.html')
DRAFT = re.search(r"useDraft\.ts', t: `(.*?)` \}", open(MOCK, encoding='utf-8').read(), re.S).group(1)
with browser() as br:
    srv = start(build(REPO), project({'web/editor/hooks/useDraft.ts': DRAFT})); pg = page(br, srv.url); ready(pg); pg.set_viewport_size({'width': VW, 'height': 900}); open_file(pg, 'useDraft.ts'); ev(pg, "setEdH(1)")
    mock = page(br, 'file://' + MOCK); mock.set_viewport_size({'width': VW, 'height': 900}); mock.keyboard.press('Alt+2'); mock.add_style_tag(content='nav { display: none !important; } #bg { background: none !important; }')
    ev(pg, "(() => { ta.focus(); ta.setSelectionRange(0, 0); peekOpen('file'); })()"); pg.fill('#pkIn', 'isDraftOpen'); ev(pg, "pk.how.ab || peekHow('ab')")
    for _ in range(3): key(pg, 'ArrowDown', .05)
    for tone, theme in (('dark', 'маяк'), ('light', 'пыль')):
        ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === '{theme}'))"); mock.evaluate("l => { document.body.classList.toggle('light', l); draw(); }", tone == 'light'); time.sleep(1.5)
        a, b = base64.b64encode(mock.screenshot()).decode(), base64.b64encode(pg.screenshot()).decode()
        two = br.new_page(viewport={'width': VW * 2 + 12, 'height': 900}); two.set_content(f'<body style="margin:0;display:flex;gap:12px;background:#f0f"><img src="data:image/png;base64,{a}"><img src="data:image/png;base64,{b}">'); time.sleep(.3)
        two.screenshot(path=os.path.join(OUT, f'd496_threads_{tone}.png')); two.close()
    key(pg, 'Escape'); mock.keyboard.press('Alt+5')
    for tone, theme in (('dark', 'маяк'), ('light', 'пыль')):
        ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === '{theme}'))"); mock.evaluate("l => { document.body.classList.toggle('light', l); draw(); }", tone == 'light')
        for name, h in (('', 1), ('_full', 2)):
            ev(pg, f"(() => {{ pkOn() && peekClose(); setEdH({h}); const p = ta.value.indexOf('isDraftOpen'); ta.focus(); ta.setSelectionRange(p, p + 11); peekOpen('file'); }})()")
            for _ in range(3): key(pg, 'ArrowDown', .05)
            ev(pg, "$('pkIn').setSelectionRange(11, 11)"); time.sleep(1.8); a, b = base64.b64encode(mock.screenshot()).decode(), base64.b64encode(pg.screenshot()).decode()
            two = br.new_page(viewport={'width': VW * 2 + 12, 'height': 900}); two.set_content(f'<body style="margin:0;display:flex;gap:12px;background:#f0f"><img src="data:image/png;base64,{a}"><img src="data:image/png;base64,{b}">'); time.sleep(.3)
            two.screenshot(path=os.path.join(OUT, f'd496_over_{tone}{name}.png')); two.close()
    print(OUT, pg.errs); stop(srv)
