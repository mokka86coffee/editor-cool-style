# The short phrase of an error (web/js/editor/diag-short.js): real TypeScript and ESLint messages → what the owner reads.
#   python3 .claude/tests/diag_short.py
import pathlib
from beacon_test import *

SRC = os.path.join(REPO, 'web', 'js', 'editor', 'diag-short.js')
TS_CASES = [
    ('TS2304', "Cannot find name 'columnCounthh'.", 'нет имени <b>columnCounthh</b>'),
    ('TS2552', "Cannot find name 'columnCounthh'. Did you mean 'columnCount'?", 'нет имени <b>columnCounthh</b>'),
    ('TS2339', "Property 'foo' does not exist on type '{ a: number; b: string; }'.", 'нет свойства <b>foo</b>'),
    ('TS2551', "Property 'lenght' does not exist on type 'string'. Did you mean 'length'?", 'нет свойства <b>lenght</b>'),
    ('TS2740', "Type '{ _ref: RefObject<HTMLDivElement>; columnCount: any; }' is missing the following properties from type 'ICanvasGridWrapperProps': freezedData, offset, columnWidth, rowHeight, and 2 more.", 'не хватает <b>6</b> свойств'),
    ('TS2739', "Type '{}' is missing the following properties from type 'Props': a, b", 'не хватает <b>2</b> свойств'),
    ('TS2741', "Property 'rowHeight' is missing in type '{ a: number; }' but required in type 'Props'.", 'не хватает свойства <b>rowHeight</b>'),
    ('TS2345', "Argument of type '{ id: string; }' is not assignable to parameter of type 'Props'.\n  Object literal may only specify known properties, but 'onSelect' does not exist in type 'Props'. Did you mean to write 'onSelectItem'?", 'лишнее свойство <b>onSelect</b>'),
    ('TS2345', "Argument of type 'string' is not assignable to parameter of type 'number'.", 'аргумент: нужен <b>number</b>, а тут <b>string</b>'),
    ('TS2345', "Argument of type '(a: number) => void' is not assignable to parameter of type '(a: string, b: string) => string'.", 'не тот аргумент'),
    ('TS2322', "Type 'string | undefined' is not assignable to type 'string'.\n  Type 'undefined' is not assignable to type 'string'.", 'нужен <b>string</b>, а тут <b>undefined</b>'),
    ('TS2322', "Type '{ a: number; }' is not assignable to type 'Props'.", 'не подходит к <b>Props</b>'),
    ('TS2322', "Type '\"c\"' is not assignable to type '\"a\" | \"b\"'.", 'нужен <b>&quot;a&quot; | &quot;b&quot;</b>, а тут <b>&quot;c&quot;</b>'),
    ('TS2322', "Type '{ a: number; }' is not assignable to type '{ b: string; }'.", 'не тот тип'),
    ('TS2769', "No overload matches this call.\n  Overload 1 of 2, '(a: number): void', gave the following error.\n    Argument of type 'string' is not assignable to parameter of type 'number'.", 'аргумент: нужен <b>number</b>, а тут <b>string</b>'),
    ('TS2769', "No overload matches this call.", 'ни один вариант вызова не подходит'),
    ('TS2353', "Object literal may only specify known properties, and 'x' does not exist in type 'Props'.", 'лишнее свойство <b>x</b>'),
    ('TS2344', "Type 'string' does not satisfy the constraint 'number'.", 'нужен <b>number</b>, а тут <b>string</b>'),
    ('TS2554', "Expected 2 arguments, but got 1.", 'аргументов: нужно <b>2</b>, а тут <b>1</b>'),
    ('TS2555', "Expected at least 2 arguments, but got 1.", 'аргументов: нужно от <b>2</b>, а тут <b>1</b>'),
    ('TS2307', "Cannot find module './gridd' or its corresponding type declarations.", 'нет модуля <b>./gridd</b>'),
    ('TS2305', "Module '\"./grid\"' has no exported member 'Gridd'.", 'в <b>./grid</b> нет <b>Gridd</b>'),
    ('TS2724', "'\"./grid\"' has no exported member named 'Gridd'. Did you mean 'Grid'?", 'в <b>./grid</b> нет <b>Gridd</b>'),
    ('TS1192', "Module '\"./grid\"' has no default export.", 'в <b>./grid</b> нет default'),
    ('TS6133', "'useMemo' is declared but its value is never read.", '<b>useMemo</b> не используется'),
    ('TS18048', "'props.items' is possibly 'undefined'.", '<b>props.items</b> может быть undefined'),
    ('TS2533', "Object is possibly 'null' or 'undefined'.", 'может быть null или undefined'),
    ('TS7006', "Parameter 'e' implicitly has an 'any' type.", 'у <b>e</b> нет типа'),
    ('TS2588', "Cannot assign to 'n' because it is a constant.", '<b>n</b> менять нельзя'),
    ('TS2746', "This JSX tag's 'children' prop expects a single child of type 'Element', but multiple children were provided.", 'внутри должен быть один элемент'),
    ('TS2786', "'Foo' cannot be used as a JSX component.\n  Its return type 'void' is not a valid JSX element.", '<b>Foo</b> — не компонент'),
    ('TS17008', "JSX element 'div' has no corresponding closing tag.", 'не закрыт тег <b>div</b>'),
    ('TS1381', "Unexpected token. Did you mean `{'}'}` or `&rbrace;`?", 'лишняя <b>}</b> в JSX'),
    ('TS1005', "'}' expected.", 'не хватает <b>}</b>'),
    ('TS1127', "Invalid character.", 'лишний знак'),
]
LINT_CASES = [
    ('no-unused-vars', "'a' is assigned a value but never used.", '<b>a</b> не используется'),
    ('@typescript-eslint/no-unused-vars', "'a' is defined but never used. Allowed unused args must match /^_/u.", '<b>a</b> не используется'),
    ('no-undef', "'foo' is not defined.", 'нет имени <b>foo</b>'),
    ('react-hooks/exhaustive-deps', "React Hook useEffect has a missing dependency: 'columnCount'. Either include it or remove the dependency array.", 'в зависимостях нет <b>columnCount</b>'),
    ('react-hooks/exhaustive-deps', "React Hook useMemo has missing dependencies: 'a', 'b', and 'props.c'. Either include them or remove the dependency array.", 'в зависимостях нет <b>a</b>, <b>b</b>, <b>props.c</b>'),
    ('react-hooks/exhaustive-deps', "React Hook useMemo has an unnecessary dependency: 'x'. Either exclude it or remove the dependency array.", 'лишнее в зависимостях: <b>x</b>'),
    ('react-hooks/rules-of-hooks', 'React Hook "useState" is called conditionally. React Hooks must be called in the exact same order in every component render.', 'хук <b>useState</b> не на своём месте'),
    ('prefer-const', "'n' is never reassigned. Use 'const' instead.", '<b>n</b> не меняется, нужен const'),
    ('react/jsx-key', 'Missing "key" prop for element in iterator', 'нет <b>key</b>'),
    ('eqeqeq', "Expected '===' and instead saw '=='.", 'нужно <b>===</b> вместо <b>==</b>'),
    ('import/no-unresolved', "Unable to resolve path to module './x'.", 'нет модуля <b>./x</b>'),
]
REST = [   # nothing in the table: the first sentence in English, shortened
    ('', 'Parsing error: Invalid character.', 'invalid character'),
    ('TS9999', "This JSX tag's children prop can't take 'x' here. More text.", "this JSX tag's children prop can't take <b>x</b> here"),
    ('TS9999', "Type '{ a: number; }' is odd. Did you mean 'b'?", 'type … is odd'),
    ('TS9999', "JSX is odd.\n  Second line.", 'JSX is odd'),
    ('TS9999', "File 'a. b.ts' is odd.", 'file <b>a. b.ts</b> is odd'),
    ('TS2304', "Не найдено имя.", 'не найдено имя'),   # the code is known, the text is not
    ('constructor', "Odd <img src=x onerror=alert(1)>", 'odd &lt;img src=x onerror=alert(1)>'),
    ('TS2304', "Cannot find name '<i>&'.", 'нет имени <b>&lt;i>&amp;</b>'),
]
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    if os.path.exists(SRC) and pg.evaluate("typeof dgShort") == 'undefined': pg.add_script_tag(path=SRC)
    there = pg.evaluate("typeof dgShort") == 'function'
    check('dgShort is there', there)
    if there:
        for code, msg, want in TS_CASES + LINT_CASES + REST:
            got = pg.evaluate("m => dgShort(m)", {'code': code, 'msg': msg})
            check(f'{code or "no code"}: {msg[:50]!r}', got == want, f'{got!r} instead of {want!r}')
        odd = pg.evaluate("""[undefined, null, {}, { msg: '' }, { msg: null, code: 'TS2322' }, { msg: '\\n\\n', code: 'TS2769x' }, { msg: 42, code: 7 }, { msg: "'", code: 'TS2304' },
          { msg: "'''", code: '' }, { msg: '.', code: '' }].map(m => { try { return dgShort(m); } catch (e) { return e; } })""")
        check('an empty or odd message still gives a phrase', all(isinstance(s, str) and s for s in odd), odd)
        long = pg.evaluate("""[dgShort({ msg: 'word '.repeat(60) }), dgShort({ msg: "abcd 'name' ".repeat(20) })]
          .map(h => { const d = document.createElement('div'); d.innerHTML = h; return [d.textContent.length, h.endsWith('…'), d.innerHTML === h]; })""")
        check('a long message is cut to 48 characters, tags whole', all(n <= 48 and dots and same for n, dots, same in long), long)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('diag_short')
