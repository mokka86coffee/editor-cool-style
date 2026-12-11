// Превращает код пользователя в исполняемый: //? → вызов __q, import → require.
// Число строк не меняется, поэтому номера строк в ошибках и логах совпадают с файлом.

const DECL = /^(\s*)(const|let|var)\s+([A-Za-z_$][\w$]*)\s*(?::[^=]+)?=(.*?);?\s*$/
const MARK = /\/\/\?\s*$/

function convertImport(line) {
  let m
  if ((m = line.match(/^\s*import\s+\*\s+as\s+([\w$]+)\s+from\s+(['"][^'"]+['"]);?\s*$/)))
    return `const ${m[1]} = require(${m[2]});`
  if ((m = line.match(/^\s*import\s+([\w$]+)\s*,\s*\{([^}]*)\}\s*from\s+(['"][^'"]+['"]);?\s*$/)))
    return `const ${m[1]} = __def(require(${m[3]})), {${m[2].replace(/\s+as\s+/g, ': ')}} = require(${m[3]});`
  if ((m = line.match(/^\s*import\s+([\w$]+)\s+from\s+(['"][^'"]+['"]);?\s*$/)))
    return `const ${m[1]} = __def(require(${m[2]}));`
  if ((m = line.match(/^\s*import\s*\{([^}]*)\}\s*from\s+(['"][^'"]+['"]);?\s*$/)))
    return `const {${m[1].replace(/\s+as\s+/g, ': ')}} = require(${m[2]});`
  if ((m = line.match(/^\s*import\s+(['"][^'"]+['"]);?\s*$/)))
    return `require(${m[1]});`
  return null
}

function instrument(code, { ts = false } = {}) {
  const lines = code.split('\n')
  const out = lines.map((line, i) => {
    const n = i + 1
    // в TS/JSX импорты и export переводит сам компилятор
    const imp = ts ? null : convertImport(line)
    if (imp) return imp
    if (!ts) line = line.replace(/^(\s*)export\s+(default\s+)?(?=(const|let|var|function|class|async)\b)/, '$1')

    if (!MARK.test(line)) return line
    const body = line.replace(MARK, '').replace(/\s+$/, '')

    const d = body.match(DECL)
    if (d) return `${body.replace(/;?$/, '')}; __q(${n}, ${d[3]});`

    const expr = body.trim().replace(/;$/, '')
    if (!expr || /[{(\[,]$/.test(expr) || /^(if|for|while|switch|function|class|return|try)\b/.test(expr))
      return body // не выражение — пометку молча игнорируем
    const indent = body.match(/^\s*/)[0]
    return `${indent}__q(${n}, (${expr}));`
  })
  return out.join('\n')
}

module.exports = { instrument }
