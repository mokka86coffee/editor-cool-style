// The short phrase of an error for the list on the left: `dgShort(m)` → html, the names in <b>, everything else escaped (`esc`, core.js).
// `m` is a record of diag.go: {msg, code: "TS2304" | an ESLint rule | ""}. Pure: no DOM, no `cur`; `dgIndex` (diag.js) asks once per answer.
// The code picks the rows of DG_SHORT, the first whose pattern fits the message gives the phrase. No row: the first sentence in English, shortened.
// The patterns stand on the words around the quotes, not on the quotes alone: a type has quotes of its own, and so has "tag's".
// The codes and texts are checked against `ts.Diagnostics` of TypeScript 6.0.3.
const DG_CUT = 48, DG_NAME = 40, DG_TYPE = 24;
const dgClip = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
const dgB = s => `<b>${esc(dgClip(s.replace(/^"(.*)"$/, '$1'), DG_NAME))}</b>`;           // a module comes as '"./grid"'
const dgBrief = t => t.length <= DG_TYPE && !/[{(]|=>/.test(t);                           // a type worth showing
const dgNames = s => [...s.matchAll(/'([^']+)'/g)].map(x => dgB(x[1])).join(', ');

function dgNeed(is, want, arg) {                                                          // `is` stands where `want` should
  if (!dgBrief(want)) return arg ? 'не тот аргумент' : 'не тот тип';
  const w = `<b>${esc(want)}</b>`, pre = arg ? 'аргумент: ' : '';
  return dgBrief(is) ? `${pre}нужен ${w}, а тут <b>${esc(is)}</b>` : `${arg ? 'аргумент ' : ''}не подходит к ${w}`;
}
function dgMissing(list) {                                                                // "a, b, c, and 2 more."
  const more = /,? and (\d+) more\.?$/.exec(list), n = (more ? list.slice(0, more.index) : list).split(', ').length + (more ? +more[1] : 0);
  return `не хватает <b>${n}</b> ${n % 10 === 1 && n % 100 !== 11 ? 'свойства' : 'свойств'}`;
}

// A mismatch of types is a chain, a line each, and the last line that says something says it best.
const DG_CHAIN = [
  [/^Property '(.+?)' is missing in type /, 'не хватает свойства $1'],
  [/ is missing the following properties from type '.*?': (.+)$/, g => dgMissing(g[1])],
  [/^Object literal may only specify known properties, (?:and|but) '(.+?)' does not exist in type /, 'лишнее свойство $1'],
  [/ has no properties in common with type /, 'нет общих свойств'],
  [/^Type '(.*?)' is not assignable to type '(.*?)'(?:\.| with )/, g => dgNeed(g[1], g[2])],
  [/^Type '(.*?)' does not satisfy the constraint '(.*?)'\./, g => dgNeed(g[1], g[2])],
  [/^Argument of type '(.*?)' is not assignable to parameter of type '(.*?)'(?:\.| with )/, g => dgNeed(g[1], g[2], true)],
];
// [codes or rules (without the plugin), pattern of the first line or null, phrase: $1 — a name from it | a function of the match | 'chain']
const DG_ROWS = [
  ['2322 2345 2769 2344 2416 2739 2740 2741 2353 2561 2559 2820 2719 2375 2379 2412', null, 'chain'],
  ['2769', null, 'ни один вариант вызова не подходит'],
  ['2416', /^Property '(.+?)' in type '.*' is not assignable to the same property in base type '(.+?)'/, '$1 не такой, как в $2'],
  ['2304 2552 2580 2582 2584', /^Cannot find name '(.+?)'\./, 'нет имени $1'],
  ['2339 2551', /^Property '(.+?)' does not exist on type /, 'нет свойства $1'],
  ['2305 2614', /^Module '(.+?)' has no exported member '(.+?)'\./, 'в $1 нет $2'],
  ['2724', /^'(.+?)' has no exported member named '(.+?)'\./, 'в $1 нет $2'],
  ['1192 2613', /^Module '(.+?)' has no default export/, 'в $1 нет default'],
  ['2307 2792', /^Cannot find module '(.+?)'(?: or its|\.)/, 'нет модуля $1'],
  ['7016', /^Could not find a declaration file for module '(.+?)'\./, 'нет типов для $1'],
  ['2503', /^Cannot find namespace '(.+?)'/, 'нет пространства имён $1'],
  ['2749', /^'(.+?)' refers to a value/, '$1 — значение, а не тип'],
  ['2693', /^'(.+?)' only refers to a type/, '$1 — тип, а не значение'],
  ['1484 1485', /^'(.+?)' (?:is a type|resolves to)/, '$1: нужен import type'],
  ['2554', /^Expected (.+?) arguments?, but got (.+?)\.$/, 'аргументов: нужно $1, а тут $2'],
  ['2555', /^Expected at least (.+?) arguments?, but got (.+?)\.$/, 'аргументов: нужно от $1, а тут $2'],
  ['2349', null, 'это не функция'],
  ['2351', null, 'это нельзя создать через new'],
  ['18047', /^'(.+)' is possibly /, '$1 может быть null'],
  ['18048', /^'(.+)' is possibly 'undefined'/, '$1 может быть undefined'],
  ['18049', /^'(.+)' is possibly 'null' or /, '$1 может быть null или undefined'],
  ['2531 2721', null, 'может быть null'],
  ['2532 2722', null, 'может быть undefined'],
  ['2533 2723', null, 'может быть null или undefined'],
  ['18046', /^'(.+)' is of type /, 'тип $1 неизвестен'],
  ['2571', null, 'тип неизвестен'],
  ['7005 7006 7031 7034', /^(?:Variable|Parameter|Binding element) '(.+?)' implicitly has /, 'у $1 нет типа'],
  ['7053 2538', null, 'такой индекс не подходит'],
  ['2683', null, 'у <b>this</b> нет типа'],
  ['2367', null, 'никогда не равны'],
  ['2774 2801', null, 'условие всегда верно'],
  ['2365', /^Operator '(.+?)' cannot be applied/, '$1 не для этих типов'],
  ['2362', null, 'слева не число'],
  ['2363', null, 'справа не число'],
  ['2695', null, 'слева от запятой лишнее'],
  ['2352', null, 'типы слишком разные для as'],
  ['6133 6138 6196', /^(?:Property )?'(.+?)' is declared but /, '$1 не используется'],
  ['6192', null, 'импорты не используются'],
  ['6198 6199', null, 'переменные не используются'],
  ['2578', null, 'лишний <b>@ts-expect-error</b>'],
  ['7027 no-unreachable', null, 'сюда код не дойдёт'],
  ['7030 2366', null, 'return есть не везде'],
  ['2355', null, 'нет return'],
  ['2300', /^Duplicate identifier '(.+?)'/, '$1 уже есть'],
  ['2451', /^Cannot redeclare block-scoped variable '(.+?)'/, '$1 уже есть'],
  ['2448 2449 2450', /^(?:Block-scoped variable|Class|Enum) '(.+?)' used before/, '$1 — раньше объявления'],
  ['2454', /^Variable '(.+?)' is used before/, '$1 ещё без значения'],
  ['2588', /^Cannot assign to '(.+?)' because/, '$1 менять нельзя'],
  ['2540', /^Cannot assign to '(.+?)' because/, '$1 только для чтения'],
  ['2564', /^Property '(.+?)' has no initializer/, '$1 без начального значения'],
  ['2420', /^Class '(.+?)' incorrectly implements interface '(.+?)'/, '$1 не подходит к $2'],
  ['2786', /^'(.+?)' cannot be used as a JSX component/, '$1 — не компонент'],
  ['2604', /^JSX element type '(.+?)' does not have/, '$1 — не компонент'],
  ['2746', null, 'внутри должен быть один элемент'],
  ['2657', null, 'нужен один общий элемент'],
  ['17002', /^Expected corresponding JSX closing tag for '(.+?)'/, 'не закрыт тег $1'],
  ['17008', /^JSX element '(.+?)' has no corresponding/, 'не закрыт тег $1'],
  ['17004', null, 'JSX не включён'],
  ['1381', null, 'лишняя <b>}</b> в JSX'],
  ['1382', null, 'лишняя <b>&gt;</b> в JSX'],
  ['1308', null, '<b>await</b> вне async'],
  ['1005', /^'(.+?)' expected\.$/, 'не хватает $1'],
  ['1109', null, 'нужно выражение'],
  ['1128', null, 'нужна инструкция'],
  ['1003', null, 'нужно имя'],
  ['1002', null, 'строка не закрыта'],
  ['1160', null, 'шаблон не закрыт'],
  ['1161', null, 'регулярка не закрыта'],
  ['1127', null, 'лишний знак'],

  ['no-unused-vars', /^'(.+?)' is (?:defined|assigned a value) but /, '$1 не используется'],
  ['no-undef', /^'(.+?)' is not defined/, 'нет имени $1'],
  ['exhaustive-deps', / missing dependenc(?:y|ies): (.+?)\. Either /, g => 'в зависимостях нет ' + dgNames(g[1])],
  ['exhaustive-deps', / unnecessary dependenc(?:y|ies): (.+?)\. Either /, g => 'лишнее в зависимостях: ' + dgNames(g[1])],
  ['rules-of-hooks', /^React Hook "(.+?)"/, 'хук $1 не на своём месте'],
  ['prefer-const', /^'(.+?)' is never reassigned/, '$1 не меняется, нужен const'],
  ['jsx-key', null, 'нет <b>key</b>'],
  ['no-shadow', /^'(.+?)' is already /, '$1 уже есть снаружи'],
  ['prettier', null, 'формат'],
  ['no-explicit-any', null, 'тип <b>any</b>'],
  ['no-console', null, 'остался <b>console</b>'],
  ['no-debugger', null, 'остался <b>debugger</b>'],
  ['eqeqeq', /^Expected '(.+?)' and instead saw '(.+?)'/, 'нужно $1 вместо $2'],
  ['no-empty', null, 'пустой блок'],
  ['no-unresolved', /^Unable to resolve path to module '(.+?)'/, 'нет модуля $1'],

  // Go: the code is the name gopls gives (gopls.go), the texts are those of go 1.27
  ['UndeclaredName UndeclaredImportedName', /^undefined: (.+)$/, 'нет имени $1'],
  ['MissingFieldOrMethod', /^\S+ undefined \(type .+ has no field or method (\w+)/, 'нет поля или метода $1'],
  ['UnusedImport', /^"(.+?)" imported (?:as \S+ )?and not used/, 'импорт $1 не используется'],
  ['UnusedVar', /^declared and not used: (.+)$/, '$1 не используется'],
  ['IncompatibleAssign', /^cannot use .+ \((?:.* of (?:\w+ )?type (.+?)|untyped (\w+) .*|.*)\) as (.+?) value in (argument)?/, g => dgNeed(g[1] || g[2] || '', g[3], !!g[4])],
  ['WrongArgCount', /^not enough arguments in call to (.+)$/, 'не хватает аргументов у $1'],
  ['WrongArgCount', /^too many arguments in call to (.+)$/, 'лишние аргументы у $1'],
  ['MissingReturn', null, 'нет <b>return</b> в конце'],
  ['BrokenImport', /^could not import (\S+)/, 'нет модуля $1'],
];
const DG_SHORT = new Map();                                                               // code → its rows, in order
for (const [codes, re, say] of DG_ROWS) for (const c of codes.split(' ')) DG_SHORT.set(c, [...DG_SHORT.get(c) || [], [re, say]]);

function dgSay(line, re, say) {
  const g = re ? re.exec(line) : [];
  return !g ? '' : typeof say === 'function' ? say(g) : say.replace(/\$(\d)/g, (_, i) => dgB(g[i]));
}
function dgChain(lines) {
  for (let i = lines.length - 1; i >= 0; i--) for (const [re, say] of DG_CHAIN) { const s = dgSay(lines[i], re, say); if (s) return s; }
  return '';
}
function dgRest(line) {                                                                   // no row: the first sentence, long quotes as "…", 48 characters
  const names = [], s = line.replace(/^Parsing error: /, '')
    .replace(/(^|[\s(])'(.+?)'(?=[\s.,:;)?!]|$)/g, (_, a, q) => a + (dgBrief(q) ? '\u0001' + (names.push(q) - 1) + '\u0002' : '…'))   // an apostrophe has a letter before it
    .split(/\. | Did you mean/)[0].replace(/\.$/, '').trim();
  let out = '', left = DG_CUT - 1;
  const parts = s.replace(/^\p{Lu}(?!\p{Lu})/u, c => c.toLowerCase()).split(/\u0001(\d+)\u0002/);          // every odd part is a name
  const len = parts.reduce((n, p, i) => n + (i % 2 ? names[p] : p).length, 0);
  if (len <= DG_CUT) left = DG_CUT;
  for (let i = 0; i < parts.length && left > 0; i++) {
    const t = (i % 2 ? names[parts[i]] : parts[i]).slice(0, left); left -= t.length;
    if (t) out += i % 2 ? `<b>${esc(t)}</b>` : esc(t);
  }
  return len > DG_CUT ? out + '…' : out;
}
function dgShort(m) {
  const lines = String(m && m.msg || '').split('\n').map(s => s.trim()).filter(Boolean), code = String(m && m.code || '').replace(/^TS(?=\d)|^.*\//, '');
  if (!lines.length) return 'ошибка';
  for (const [re, say] of DG_SHORT.get(code) || []) { const s = say === 'chain' ? dgChain(lines) : dgSay(lines[0], re, say); if (s) return s; }
  return dgRest(lines[0]) || 'ошибка';
}
