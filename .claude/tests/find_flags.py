# The three switches of the search window, one set for both searches: Aa (the case counts), ab (the whole word), .* (a pattern). Counts in the file and
# across the project with each and together, a wrong pattern (no results, the field is marked), the focus, a reload, and a search with all of them off as it was.
#   python3 .claude/tests/find_flags.py
from beacon_test import *

A = 'const name = 1;\nconst nameFrom = 2;\nconst Name = 3;\nconst ringName = 4;\nconst last = name + nameFrom;\nимя имяДлинное\nfoo(bar) a{b}\n'
FILES = {'a.ts': A, 'b.ts': A.replace('\n', '\r\n')}
HITS = "pk.hits.flatMap(h => (h.m || [[h.at, h.at + h.n]]).map(([a, b]) => h.path + ':' + h.line + ':' + (h.m ? ta.value.split('\\n')[h.line - 1] : h.text).slice(a, b))).sort()"   # in the file an entry is a line with all its places
def flags(pg, want):
    for k in ('aa', 'ab', 're'):
        if ev(pg, f"!!pk.how.{k}") != (k in want): pg.click(f'#pkHow [data-how="{k}"]')
def look(pg, q, want=''):
    flags(pg, want.split()); pg.fill('#pkIn', q)
    if ev(pg, "pk.scope") == 'proj': time.sleep(.1); waits(pg, "pk.note !== 'ищу…'", 'the answer')
    return ev(pg, HITS)
def lines(hits, path='a.ts'): return [int(h.split(':')[1]) for h in hits if h.startswith(path)]
# query, switches, lines in the file (one for each match), the same across the project (one for a line)
CASES = [('name', '', [1, 2, 3, 4, 5, 5]), ('Name', '', [1, 2, 3, 4, 5, 5]), ('NAME', 'ab', [1, 3, 5]), ('N.ME', 're', [1, 2, 3, 4, 5, 5]), ('Name', 'aa', [3, 4]), ('name', 'aa', [1, 2, 5, 5]), ('name', 'ab', [1, 3, 5]), ('name', 'aa ab', [1, 5]), ('Name', 'aa ab', [3]),
         ('имя', 'ab', [6]), ('foo(', 'ab', [7]), ('n.me', '', []), ('n.me', 're', [1, 2, 3, 4, 5, 5]), ('n.me', 're aa', [1, 2, 5, 5]), ('n.me', 're ab', [1, 3, 5]), ('n.me', 're aa ab', [1, 5]),
         ('name|nameFrom', 're ab aa', [1, 2, 5, 5]), ('^const \\w+ = \\d;$', 're', [1, 2, 3, 4]), ('a{b}', 're', [7]), ('\\bname\\b', 're aa', [1, 5]), ('\\Sing', 're', [4]), ('[[:alpha:]]+ing', 're', [4]), ('[[:digit:]];', 're', [1, 2, 3, 4]), ('[]{]b', 're', [7]), ('(?i)NAME', 're aa', [1, 2, 3, 4, 5, 5]),
         ('\\Aconst', 're', [1, 2, 3, 4, 5]), ('= 4;\\z', 're', [4]), ('x*', 're', [])]

BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES)); pg = page(br, srv.url); waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); open_file(pg, 'a.ts')
    ev(pg, "peekOpen('file')")
    if not check('three switches in the field, all off', ev(pg, "[...document.querySelectorAll('#pkHow button')].map(b => b.dataset.how + b.getAttribute('aria-pressed') + !!b.getAttribute('aria-label')).join()") == 'aafalsetrue,abfalsetrue,refalsetrue'): stop(srv); done('find_flags')
    for q, how, want in CASES:
        got = look(pg, q, how); check(f'file: {q} [{how}]', lines(got) == want, got)
    check('file: the whole match is marked', look(pg, 'name\\w+', 're aa') == ['a.ts:2:nameFrom', 'a.ts:5:nameFrom'])
    flags(pg, []); pg.fill('#pkIn', 'name'); n = ev(pg, "pk.hits.length"); pg.click('#pkHow [data-how="ab"]')
    check('a click: the results are new at once, the focus is in the field', n == 5 and ev(pg, "pk.hits.length") == 3 and ev(pg, "document.activeElement.id") == 'pkIn' and ev(pg, "$('pkCount').textContent") == '3' and ev(pg, "$('pkScope').textContent") == 'в файле1-е')
    WRONG = "[pk.hits.length, $('pkIn').getAttribute('aria-invalid'), $('pkList').textContent + $('pkCount').textContent, $('peek').classList.contains('bad')]"
    TIP = "$('pkTip').textContent"; check('the line below, the mouse on the switch: what a click does and the numbers', ev(pg, TIP) == 'слово целикомвыключить: 3 → 6', ev(pg, TIP))
    pg.hover('#pkHow [data-how="aa"]'); check('another switch', ev(pg, TIP) == 'учитывать регистрвключить: 3 → 2', ev(pg, TIP))
    look(pg, 'name', 'aa ab'); pg.hover('#pkPrev'); check('no mouse on them: the names of those that are on', ev(pg, TIP) == 'учитывать регистр · слово целиком', ev(pg, TIP))
    look(pg, 'na(me', 're'); check('file: a wrong pattern: nothing found, the field is marked', ev(pg, WRONG) == [0, 'true', 'в выражении ошибка0', True], ev(pg, WRONG))
    for q in ('(?U)name', '[[:^alpha:]]x', '[[:nope:]]', 'a(?i)b'):
        look(pg, q, 're'); check(f'file: {q}: not translated, a wrong pattern', ev(pg, WRONG)[:2] == [0, 'true'], ev(pg, WRONG))
    flags(pg, []); check('the pattern switched off: the mark is gone', ev(pg, "$('pkIn').getAttribute('aria-invalid')") == 'false')
    ev(pg, "peekOpen('proj')"); look(pg, 'name')
    ev(pg, "(() => { window.asked = 0; const real = call; call = (op, a) => { if (op === 'search') window.asked++; return real(op, a); }; })()")
    pg.hover('#pkHow [data-how="ab"]'); waits(pg, TIP + ".includes('→')", 'the number')
    check('across the project: the numbers now and after', ev(pg, TIP) == 'слово целикомвключить: 10 → 6' and ev(pg, 'asked') == 1, (ev(pg, TIP), ev(pg, 'asked')))
    pg.hover('#pkPrev'); pg.hover('#pkHow [data-how="ab"]'); key(pg, 'ArrowDown', .3)
    check('the same switch again: no second request', ev(pg, TIP) == 'слово целикомвключить: 10 → 6' and ev(pg, 'asked') == 1, (ev(pg, TIP), ev(pg, 'asked')))
    look(pg, 'Name'); waits(pg, TIP + ".includes('→')", 'the number'); check('another query: asked afresh', ev(pg, TIP) == 'слово целикомвключить: 10 → 6' and ev(pg, 'asked') == 3, (ev(pg, TIP), ev(pg, 'asked')))
    for q, how in (('', ''), ('na(me', 're')):
        look(pg, q, how); ev(pg, "window.asked = 0"); pg.hover('#pkPrev'); pg.hover('#pkHow [data-how="ab"]'); time.sleep(.3)
        check(f'across the project, «{q}»: no numbers, no request', ev(pg, TIP) == 'слово целикомвключить' and ev(pg, 'asked') == 0, (ev(pg, TIP), ev(pg, 'asked')))
    flags(pg, [])
    for q, how, want in CASES:
        got = look(pg, q, how); w = sorted(set(want)); check(f'project: {q} [{how}]', lines(got) == w and lines(got, 'b.ts') == w, got)
    look(pg, 'na(me', 're'); check('project: a wrong pattern: nothing found, the field is marked', ev(pg, WRONG) == [0, 'true', 'в выражении ошибка0', True], ev(pg, WRONG))
    look(pg, 'name', 're'); check('project: a right one after it', ev(pg, WRONG)[:2] == [10, 'false'])
    look(pg, 'n.me', 're ab'); key(pg, 'Enter', .5); check('Enter: the found text is selected', ev(pg, "ta.value.slice(ta.selectionStart, ta.selectionEnd)") == 'name')
    ev(pg, "(() => { ta.setSelectionRange(8, 8); peekOpen('proj', true); })()"); waits(pg, "pk.note !== 'ищу…'", 'the answer'); check('«определение» does not read the switches', lines(ev(pg, HITS)) == [1, 5], ev(pg, HITS))
    pg.click('#pkHow [data-how="ab"]'); waits(pg, "pk.note !== 'ищу…'", 'the answer'); check('a switch there makes it a search for the text', ev(pg, "$('pkScope').firstChild.data") == 'в проекте' and len(ev(pg, "pk.hits")) == 10)
    flags(pg, ['aa', 're']); time.sleep(.4); pg.reload(); waits(pg, lambda s: s['ws'] == 1, 'the page again'); ev(pg, "peekOpen('proj')")
    check('a reload keeps the switches', ev(pg, "[...document.querySelectorAll('#pkHow button')].map(b => b.getAttribute('aria-pressed')).join()") == 'true,false,true')
    check('no errors on the page', not pg.errs, pg.errs)
    stop(srv)
done('find_flags')
