# D507: the names box (js/editor/complete.js) after a dot, in an import, and its freshness. After a dot in TS/JS only the service's names: no
# answer or an empty one — no box, the words of the file never stand in; without a dot and in a .go file the words are as before; an answer does
# not outlive the box; `import {` over several lines; one `complete` for a word, none at rest. The real TypeScript service.
#   python3 .claude/tests/cmp_page.py
from beacon_test import *

need_ts('cmp_page')
WORDS = ''.join(f'const USERS_CONST_{i} = {i};\n' for i in range(7))
MAIN = "import { OBJ } from './obj';\n" + WORDS
d = project({'tsconfig.json': TSCONFIG, 'package.json': '{"name":"p"}',
             'obj.ts': "export const OBJ = { USER: 'u', ADMIN: 'a', GUEST: 'g' };\nexport const farHelper = 1;\n",
             'main.ts': MAIN, 'late.ts': "\nconst q = 1;\nimport { OBJ } from './obj';\n",
             'multi.ts': "import {\n  \n} from './obj';\nconst OBJECT_WORD = 1;\n", 'nofrom.ts': 'const farLocal = 1;\n',
             'plain.js': "const thing = { usable: 1 };\nconst userWord = 2;\n",
             'web/tsconfig.json': '{"compilerOptions": {"module": "esnext", "moduleResolution": "bundler", "target": "es2020", "paths": {"@/*": ["./lib/*"]}}}',
             'web/path.ts': '\n', 'web/obj.ts': 'export const o = 1;\n', 'web/other.ts': 'export const p = 1;\n', 'web/old.js': '\n',
             'web/sub/deep.ts': 'export const deep = 1;\n', 'web/sub/two-part.ts': 'export const two = 1;\n', 'web/lib/util.ts': 'export const u = 1;\n',
             'app.go': 'package main\n\nfunc Printer() {\n}\n'})
link_ts(d)
MOCK = """(() => { window.__st = ''; window.__n = 0; const c = call; window.call = (op, a) => { if (op !== 'complete') return c(op, a); __n++;
  return __st ? Promise.resolve({ ok: true, state: __st, items: [] }) : c(op, a); }; })()"""

def names(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => r()))"); return ev(pg, "CMP.open ? CMP.items.map(x => x.w) : null")
def at(pg, i): ev(pg, f"(() => {{ ta.focus(); const i = {i}; ta.setSelectionRange(i, i); ta.dispatchEvent(new Event('keyup')); }})()"); time.sleep(.05)
def fresh(pg): key(pg, 'Escape', .05); at(pg, 'ta.value.length'); pg.keyboard.insert_text(';\n'); time.sleep(.1)   # `;`: an unfinished `OBJ.` above would run into this line
def typed(pg, s, pause=.5): fresh(pg); pg.keyboard.type(s); time.sleep(pause); return names(pg)
def until(pg, cond, t=8):
    end = time.time() + t
    while time.time() < end and not cond(names(pg) or []): time.sleep(.05)
    return names(pg)

with browser() as br:
    srv = start(build(), d, cwd=REPO); pg = page(br, srv.url, OPS); ready(pg); open_file(pg, 'main.ts'); ev(pg, MOCK)
    fresh(pg); pg.keyboard.type('OBJ.'); n = until(pg, lambda n: 'USER' in n, 30)
    check('`OBJ.`: the fields, once the service is up', sorted(n or []) == ['ADMIN', 'GUEST', 'USER'], n)

    # after a dot
    n = typed(pg, 'OBJ.US'); check('`OBJ.US`: USER and nothing else', n == ['USER'], n)
    n = typed(pg, 'OBJ?.US'); check('`OBJ?.US`: the same', n == ['USER'], n)
    n = typed(pg, 'OBJ!.US'); check('`OBJ!.US`: the same', n == ['USER'], n)
    n = typed(pg, "'x'.toUpperC"); check("`'x'.toUpperC`: a method of the string", n == ['toUpperCase'], n)
    n = typed(pg, 'OBJ.USERS'); check('`OBJ.USERS`: no such field, no box', n is None, n)
    n = typed(pg, 'zzz.US'); check('`zzz.US`: an unknown type, no box', n is None, n)
    n = typed(pg, 'US'); check('`US`: the words of the file as before', n and 'USERS_CONST_0' in n, n)
    n = typed(pg, '[...US'); check('`...US`: a spread is not a dot, the words are here', n and 'USERS_CONST_0' in n, n)
    n0 = ev(pg, '__n'); n = typed(pg, 'x = 1.'); check('`1.`: a number, no box and no request for it', n is None and ev(pg, '__n') == n0, [n, ev(pg, '__n') - n0])

    # no answer
    ev(pg, "__st = 'starting'"); n = typed(pg, 'OBJ.US'); check('starting: no box after a dot', n is None, n)
    ev(pg, "__st = ''"); n = until(pg, lambda n: n, 3); check('… then ready: the field comes by itself', n == ['USER'], n)
    ev(pg, "__st = 'starting'"); n = typed(pg, 'US'); check('starting, no dot: the words of the file', n and 'USERS_CONST_0' in n, n)
    ev(pg, "__st = 'none'"); n = typed(pg, 'OBJ.US'); check('none: no box after a dot', n is None, n)
    n0 = ev(pg, '__n'); n = typed(pg, 'OBJ.US'); check('none, the 30 s after it: no box, no request', n is None and ev(pg, '__n') == n0, [n, ev(pg, '__n') - n0])
    n = typed(pg, 'US'); check('none, no dot: the words of the file', n and 'USERS_CONST_0' in n, n)
    ev(pg, "(__st = '', CMP.none.clear())"); n = typed(pg, 'OBJ.US'); check('ready again: the field', n == ['USER'], n)

    # how many requests
    fresh(pg); time.sleep(.3); n0 = ops(pg, 'complete'); pg.keyboard.type('OBJ.'); until(pg, lambda n: n); pg.keyboard.type('USE', delay=90); time.sleep(.3)
    check('one request for a word after a dot', ops(pg, 'complete') - n0 == 1 and names(pg) == ['USER'], [ops(pg, 'complete') - n0, names(pg)])
    n0 = ops(pg, 'complete'); time.sleep(2); check('two seconds of rest: none', ops(pg, 'complete') == n0, ops(pg, 'complete') - n0)
    fresh(pg); time.sleep(.3); n0 = ops(pg, 'complete'); pg.keyboard.type('zzz.'); time.sleep(.4); pg.keyboard.type('USE', delay=90); time.sleep(.3)
    check('one request when the answer is empty', ops(pg, 'complete') - n0 == 1, ops(pg, 'complete') - n0)

    # the answer does not outlive the box: the same place, another truth
    open_file(pg, 'late.ts'); at(pg, 0); pg.keyboard.type('OBJ.'); until(pg, lambda n: n); pg.keyboard.type('US'); n = until(pg, lambda n: n == ['USER'], 2)
    check('the import is below: USER', n == ['USER'], n); key(pg, 'Escape')
    ev(pg, "(() => { const i = ta.value.indexOf('import'); ta.setSelectionRange(i, ta.value.length); })()"); key(pg, 'Backspace')
    at(pg, 6); key(pg, 'Backspace'); key(pg, 'Backspace'); pg.keyboard.type('US'); time.sleep(.6)
    check('the import is gone: the old list is too', 'import' not in text(pg) and names(pg) is None, [names(pg), text(pg)])
    open_file(pg, 'main.ts'); fresh(pg); pos = ev(pg, 'ta.selectionStart'); pg.keyboard.type('OBJ.'); until(pg, lambda n: n); key(pg, 'Escape')
    open_file(pg, 'obj.ts'); type_text(pg, "export const OBJ = { USAGE: 'u' };\nexport const farHelper = 1;\n"); save(pg); time.sleep(1.5)
    open_file(pg, 'main.ts'); at(pg, pos + 4); key(pg, 'Backspace'); pg.keyboard.type('.'); n = until(pg, lambda n: n == ['USAGE'], 4)
    check('the object changed in its file: its new fields', n == ['USAGE'], n)

    # import over several lines
    open_file(pg, 'multi.ts'); at(pg, "ta.value.indexOf('\\n') + 2"); pg.keyboard.type(' '); n = until(pg, lambda n: 'OBJ' in n, 4)
    check('`import {` ⏎ an empty place: the names of the module', n and 'OBJ' in n and 'farHelper' in n, n)
    key(pg, 'Escape'); key(pg, 'Backspace', .3); pg.keyboard.type('O'); n = until(pg, lambda n: n, 3); check('… one letter', n == ['OBJ'], n)
    pg.keyboard.type('B'); time.sleep(.4); n = names(pg); check('… two letters: no words of the file', n == ['OBJ'], n)
    key(pg, 'Tab'); pg.keyboard.type(', f'); n = until(pg, lambda n: n, 3); check('… after a comma on the line', n == ['farHelper'], n)
    key(pg, 'Escape'); at(pg, 'ta.value.length'); pg.keyboard.type('O'); time.sleep(.4); n = names(pg); check('one letter below the import: no box', n is None, n)
    open_file(pg, 'nofrom.ts'); n = typed(pg, 'import { fa'); check('`import { fa` with no `from`: the words of the file stay', n and 'farLocal' in n, n)

    # the path of an import
    open_file(pg, 'web/path.ts')
    def path(before, after='', word=None, t=4):                                              # the line `before` + `after`, the caret between; its last character is typed
        key(pg, 'Escape', .05); ev(pg, 'ta.focus(); ta.select()'); pg.keyboard.insert_text(before[:-1] + after); at(pg, len(before) - 1); pg.keyboard.type(before[-1])
        if word is None: time.sleep(.6)
        else: until(pg, lambda n: word in n, t)
        return names(pg)
    def pick(name): ev(pg, f"CMP.i = CMP.items.findIndex(x => x.w === '{name}')"); key(pg, 'Tab', .1); return text(pg)
    n = path("import { o } from './", "';", 'obj', 20); check("`from './`: files and folders", n and {'obj', 'other', 'sub', 'lib'} <= set(n) and 'import' not in n, n)
    t = pick('obj') if n else text(pg); check('a file picked: its name, the quote stays', t == "import { o } from './obj';", t)
    pg.keyboard.press('ControlOrMeta+z'); time.sleep(.1); t = text(pg); check('… one undo takes it back', t == "import { o } from './';", t)
    n = path("import { o } from './", "';", 'sub'); t = pick('sub') if n else text(pg); check('a folder picked: no slash after it', t == "import { o } from './sub';", t)
    n0 = ops(pg, 'complete'); pg.keyboard.type('/'); n = until(pg, lambda n: 'deep' in n, 4); check("`./sub/`: the files of the folder, one request", n == ['deep', 'two-part'] and ops(pg, 'complete') - n0 == 1, [n, ops(pg, 'complete') - n0])
    pg.keyboard.type('two-p', delay=60); time.sleep(.3); n = names(pg); check('a name with `-`: still one word, no more requests', n == ['two-part'] and ops(pg, 'complete') - n0 == 1, [n, ops(pg, 'complete') - n0])
    n0 = ops(pg, 'complete'); time.sleep(1.5); check('rest in a path: no requests', ops(pg, 'complete') == n0)
    pg.keyboard.type("'"); time.sleep(.3); n = names(pg); check('the closing quote typed over: the box is gone', n is None and text(pg) == "import { o } from './sub/two-p';", [n, text(pg)])
    n = path("import { o } from './ob", "';", 'obj'); check('`./ob`: obj', n == ['obj'], n)
    n = path("import { o } from './su", "x/deep';", 'sub'); t = pick('sub') if n else text(pg); check('the middle of a path: only its part is replaced', t == "import { o } from './sub/deep';", t)
    n = path("import { o } from './ob", '; const q = 1, r = "x", s = \'y\';', 'obj'); t = pick('obj') if n else text(pg); check('no closing quote: up to the caret', t == "import { o } from './obj; const q = 1, r = \"x\", s = 'y';", t)
    for b, a in (("import './", "';"), ("const m = import('./", "');"), ("const m = require('./", "');"), ('export * from "./', '";'), ("import {\n  o,\n} from './", "';"), ("import a from 'a'; import b from './", "';")):
        n = path(b, a, 'obj'); check(f'`{b.splitlines()[-1]}`: the files', n and 'obj' in n, n)
    n = path("import { o } from '../", "';", 'web'); check('`../`: the folder above', n and 'web' in n and 'late' in n, n)
    n = path("import { o } from '@/", "';", 'util'); print('  `@/` with paths:', n); check('`@/` with `paths`: the files of the alias', n == ['util'], n)
    n0 = ops(pg, 'complete')
    for b, a in (("const s = 'text from ./", "';"), ("const s = './", "';"), ("const s = 'import x from ./ob", "';"), ("const s = \"import x from './ob", "'\";"), ("// import x from './ob", "';"), ("import { o } from '.", "';"), ("import { o } from '..", "';"), ("a.require('./ob", "');")):
        n = path(b, a); check(f'`{b}`: no box', n is None, n)
    check('… and no requests', ops(pg, 'complete') == n0, ops(pg, 'complete') - n0)
    n = path("const objWord = 1; import('./zzz", "');"); check('no such file: no box, no words', n is None, n)
    ev(pg, "__st = 'starting'"); n = path("const objWord = 1; import('./ob", "');"); check('starting: no box in a path', n is None, n)
    ev(pg, "__st = 'none'"); n = path("const objWord = 1; import('./ob", "');"); check('none: no box in a path', n is None, n); ev(pg, "(__st = '', CMP.none.clear())")
    open_file(pg, 'web/old.js'); n = path("const m = require('./", "');", 'obj', 15); check('.js `require(`: the files', n and 'obj' in n, n)

    # .js: tsserver itself may give the words of the file; .go: as before
    open_file(pg, 'plain.js'); n = typed(pg, 'thing.us', .9); check('.js after a dot: the field, not the words', n == ['usable'], n)
    n = typed(pg, 'zzz.us', .9); check('.js, an unknown type: no box', n is None, n)
    open_file(pg, 'app.go'); n = typed(pg, 'fmt.Pr'); check('.go after a dot: the words of the file as before', n == ['Printer'], n)
    check('a clean console', not pg.errs, pg.errs); stop(srv)
done('cmp_page')
