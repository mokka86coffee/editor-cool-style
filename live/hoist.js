// Поднятие jest.mock() выше импортов — как это делают ts-jest и babel-jest.
// Вызовы вырезаются со своих мест (строки остаются, заменяются пробелами — номера строк не сдвигаются)
// и вставляются в начало первой строки, одной строкой.

const HOISTED = new Set(['mock', 'unmock', 'enableAutomock', 'disableAutomock'])

function hoistJestMocks(ts, source, fileName) {
  if (!/\bjest\s*\.\s*(mock|unmock|enableAutomock|disableAutomock)\s*\(/.test(source)) return source
  const kind = /\.tsx$/.test(fileName) ? ts.ScriptKind.TSX : /\.ts$/.test(fileName) ? ts.ScriptKind.TS
    : /\.jsx$/.test(fileName) ? ts.ScriptKind.JSX : ts.ScriptKind.JS
  const sf = ts.createSourceFile(fileName, source, ts.ScriptTarget.Latest, true, kind)
  const printer = ts.createPrinter({ removeComments: true })
  const ranges = []
  const hoisted = []
  for (const st of sf.statements) {
    if (!ts.isExpressionStatement(st) || !ts.isCallExpression(st.expression)) continue
    const callee = st.expression.expression
    if (!ts.isPropertyAccessExpression(callee) || callee.expression.getText(sf) !== 'jest') continue
    if (!HOISTED.has(callee.name.text)) continue
    ranges.push([st.getStart(sf), st.getEnd()])
    // jest может быть импортирован (import jest from 'jest') — тогда до импорта его ещё нет.
    // Наверху обращаемся к глобальному jest, который рантайм выставляет до запуска кода.
    const text = printer.printNode(ts.EmitHint.Unspecified, st, sf)
      .replace(/\bjest\s*\./g, 'globalThis.jest.')
      .replace(/\s*\n\s*/g, ' ')
    hoisted.push(text.endsWith(';') ? text : text + ';')
  }
  if (!hoisted.length) return source
  let out = source
  for (const [a, b] of ranges.reverse()) out = out.slice(0, a) + out.slice(a, b).replace(/[^\n]/g, ' ') + out.slice(b)
  return hoisted.join(' ') + ' ' + out
}

module.exports = { hoistJestMocks }
