# No browser tooltips over what the screen already shows: tabs, search results, palette rows, commit file list, git history/file rows carry no title.
# Buttons and menu items keep theirs (an explanation of what they do).
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

R = lambda f: open(os.path.join(REPO, f), encoding='utf-8').read()
check('static: tab captions set no title', 'el.title' not in R('web/js/editor/captions.js'))
check('static: search rows have no title', not re.search(r'class="pr po[^>]* title=', R('web/js/tools/peek.js')))
check('static: commit file rows have no title', not re.search(r'<label( class="again")? title=', R('web/js/tools/commit.js')))
check('static: git history rows have no title', not re.search(r'class="cm engr[^>]* title=', R('web/git.html')))
check('static: buttons keep their title', all(t in R('web/index.html') for t in ('id="termBtn" type="button" title=', 'id="rootBtn" type="button" title=')))

FILES = {'app.ts': 'export function greet(name: string) {\n    return "hi " + name;\n}\nconsole.log(greet("x"));\n'}
COUNT = "[...document.querySelectorAll('#tabs [title], #pkList [title], #palList [title], #cmFiles [title], #stick [title]')].map(e => e.id || e.className || e.tagName).join(',')"
binary = build()
with browser() as br:
    srv = start(binary, project(FILES, git=True)); pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts')
    c = lambda name, js: check('page, ' + name + ': no [title]', pg.evaluate(js) == '', pg.evaluate(js))
    c('open file', COUNT)
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'greet'); waits(pg, "document.querySelectorAll('#pkList .pr[data-i]').length >= 1", 'project search'); c('project search results', COUNT); key(pg, 'Escape')
    key(pg, 'Meta+p'); waits(pg, "!document.getElementById('pal').hidden", 'palette'); c('palette', COUNT); key(pg, 'Escape')
    pg.focus('#ta'); key(pg, 'Alt+k'); waits(pg, "!document.getElementById('cm').hidden", 'commit'); c('commit window', COUNT); key(pg, 'Escape')
    pg.focus('#ta'); key(pg, 'Alt+g'); fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    waits(pg, lambda s: fr() and fr().evaluate("document.readyState === 'complete' && /first/.test(document.body.textContent)"), 'git frame', 12)
    GC = "document.querySelectorAll('#rows [title]').length"; check('git screen history rows: no [title]', fr() is not None and fr().evaluate(GC) == 0, fr() and fr().evaluate(GC))
    check('page: a menu button keeps its title', pg.evaluate("!!document.getElementById('termBtn').title"))
    pg.context.close(); stop(srv)
done('no_title')
