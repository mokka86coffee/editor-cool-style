# Pictures, not checks: the search in a file next to the owner's final mockup (fixtures/find-mock-wide.html: Alt+1 light, Alt+2 dark) and «over the code» next to its own (fixtures/find-mock.html,
# Alt+5): the mockup on the left, ours on the right, one scale. The same file and query, the eighth place chosen, the code field at 70%; the mockup's box is put where our window stands.
#   python3 .claude/tests/find_look.py [folder] [width] [height] [dark theme] [light theme]
import base64
from beacon_test import *
A = sys.argv[1:] + [None] * 5; OUT = A[0] or TMP; VW, VH = int(A[1] or 1440), int(A[2] or 900); TONES = (('dark', A[3] or 'маяк'), ('light', A[4] or 'пыль'))
MOCK = os.path.join(REPO, '.claude/tests/fixtures/find-mock-wide.html'); OVER = os.path.join(REPO, '.claude/tests/fixtures/find-mock.html')
SRC = open(MOCK, encoding='utf-8').read(); DRAFT = re.search(r"useDraft\.ts', t: `(.*?)` \}", SRC, re.S).group(1)
MORE = ''.join(f'\n\nexport function step{i}(list: string[], at = {i}) {{\n  const rest = list.slice(at);\n  if (!rest.length) return null;\n  return rest.map((x) => x.trim()).join(\', \');\n}}' for i in range(60))   # a long file, the same in both
def two(br, mock, pg, name):
    a, b = (base64.b64encode(p.screenshot()).decode() for p in (mock, pg)); t = br.new_page(viewport={'width': VW * 2 + 12, 'height': VH})
    t.set_content(f'<body style="margin:0;display:flex;gap:12px;background:#f0f"><img src="data:image/png;base64,{a}"><img src="data:image/png;base64,{b}">'); time.sleep(.3); t.screenshot(path=os.path.join(OUT, name + '.png')); t.close()
def theme(pg, name): ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === '{name}'))"); time.sleep(1.5)
with browser() as br:
    srv = start(build(REPO), project({'web/editor/hooks/useDraft.ts': DRAFT + MORE})); pg = page(br, srv.url); ready(pg); pg.set_viewport_size({'width': VW, 'height': VH}); open_file(pg, 'useDraft.ts'); ev(pg, "setEdH(1)")
    ev(pg, "(() => { ta.focus(); ta.setSelectionRange(0, 0); peekOpen('file'); })()"); pg.fill('#pkIn', 'draft'); [key(pg, 'ArrowDown', .05) for _ in range(7)]
    g = ev(pg, "(() => { const r = $('peek').getBoundingClientRect(); return { ...RG.g, x: r.left, y: r.top }; })()"); box = f"B = {{ x: {g['x']}, y: {g['y']}, w: {g['w']}, h: {g['h']}, col: {g['col']}, cx: {g['x'] + g['cx']}, cw: {g['cw']} }}"
    html = re.sub(r'let B = \{\}; const box = \(\) => \{.*?\}; \};', lambda m: 'let B = {}; const box = () => (' + box + ');', SRC, count=1).replace(DRAFT, DRAFT + MORE); path = os.path.join(TMP, 'mock.html'); open(path, 'w', encoding='utf-8').write(html)
    mock = page(br, 'file://' + path); mock.set_viewport_size({'width': VW, 'height': VH}); mock.add_style_tag(content='nav { display: none !important; }')
    for k, (tone, name) in enumerate(TONES): theme(pg, name); mock.keyboard.press(f'Alt+{2 - k}'); time.sleep(1); two(br, mock, pg, f'find_ring_{tone}'); pg.screenshot(path=os.path.join(OUT, f'find_ring_{tone}_own.png'))
    key(pg, 'Escape'); mock.close(); ev(pg, "lsSet('beacon-find', ['ab'])"); mock = page(br, 'file://' + OVER); mock.set_viewport_size({'width': VW, 'height': VH}); mock.add_style_tag(content='nav { display: none !important; } #bg { background: none !important; }'); mock.keyboard.press('Alt+5')
    for tone, name in TONES:
        theme(pg, name); mock.evaluate("l => { document.body.classList.toggle('light', l); draw(); }", tone == 'light')
        for full, h in (('', 1), ('_full', 2)):
            ev(pg, f"(() => {{ pkOn() && peekClose(); setEdH({h}); const p = ta.value.indexOf('isDraftOpen'); ta.focus(); ta.setSelectionRange(p, p + 11); peekOpen('file'); }})()"); [key(pg, 'ArrowDown', .05) for _ in range(3)]; time.sleep(1.8); two(br, mock, pg, f'find_over_{tone}{full}')
    print(OUT, pg.errs); stop(srv)
