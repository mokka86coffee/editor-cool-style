# «тёмная камин»: the output of the terminal at rest is light, almost as the first frame of its flash; the flash ends in the same colour. Other themes as they were.
#   python3 .claude/tests/kamin_term.py        SHOT=<file without .png>: the panel 0.2 s after the output (…-flash.png) and 3 s after (….png)
from beacon_test import *
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
ROW = "[...document.querySelectorAll('#tmLog .tl')].find(e => e.textContent.includes('обычная строка номер 3'))"
ANIMS = "document.getAnimations().filter(a => a.effect.target && a.effect.target.closest('#term') && a.effect.target.classList.contains('tl'))"
REST = f"[getComputedStyle($('term')).color, getComputedStyle({ROW}).color, getComputedStyle({ROW}).textShadow]"
CMD = "clear; git -c color.status=always status; for i in 1 2 3; do echo \"обычная строка номер $i вывода команды\"; done; printf '\\e[2mбледная строка\\e[0m\\n'"
rgb = lambda c: [int(x) for x in re.findall(r'\d+', c)[:3]]
d = project({'app.ts': 'const a = 1;\n', 'old.ts': 'x\n'}, git=True); open(d + '/app.ts', 'a').write('const b = 2;\n'); open(d + '/new.ts', 'w').write('y\n'); open(d + '/old.ts', 'a').write('z\n')
subprocess.run(['git', 'add', 'old.ts'], cwd=d, check=True, env=git_env())
with browser() as br:
    srv = start(build(), d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, ON('тёмная камин')); time.sleep(1); ev(pg, "tm.on || termToggle(true)"); term_ready(pg)
    to = os.environ.get('SHOT'); snap = lambda s: to and pg.locator('#term').screenshot(path=to + s + '.png', animations='allow')
    term_run(pg, CMD); time.sleep(.15)
    last = ev(pg, f"{ANIMS}.map(a => a.effect.getKeyframes().pop().color)"); print('animated lines', len(last)); ev(pg, f"{ANIMS}.forEach(a => {{ a.pause(); a.currentTime = 200; }})"); snap('-flash'); ev(pg, f"{ANIMS}.forEach(a => a.play())"); time.sleep(3); snap('')
    c = ev(pg, REST); check('at rest the output is light', sum(rgb(c[1])) >= 600, [c, sum(rgb(c[1]))])
    check('the flash is over: no animation of a line', ev(pg, f"{ANIMS}.length") == 0)
    check('the flash ends in the colour of rest: no jump', last and all(rgb(x) == rgb(c[1]) for x in last), [last[:2], c[1]])
    check('no glow at rest, the engraving stays', '9px' not in c[2] and c[2] != 'none', c[2])
    k = ev(pg, "(() => { const t = $('term'); t.classList.add('alt'); const c = getComputedStyle(t).color; t.classList.remove('alt'); return c; })()"); check('a full screen program: as it was', k == 'rgb(143, 184, 148)', k)
    for n, want in (('светлая камин', 'rgb(142, 146, 150)'), ('маяк', 'rgb(111, 146, 114)')):
        ev(pg, f"(i => setTheme(i < 0 ? 0 : i))(THEMES.findIndex(t => t[0] === '{n}'))"); time.sleep(1); k = ev(pg, "[getComputedStyle($('term')).color, THEMES.map(t => t[0]).includes('" + n + "')]")
        print('other', n, k)
        check(f'«{n}»: the colour of before', k[1] and k[0] == want, k)
    stop(srv)
done()
