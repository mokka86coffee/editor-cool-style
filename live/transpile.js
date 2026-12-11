// TypeScript / JSX → JavaScript через компилятор TypeScript, который уже лежит внутри VS Code.
// Плюс карта строк (из source map), чтобы ошибки и логи попадали на строки исходника.

const path = require('path')
const fs = require('fs')

const cache = new Map()
// возвращает { ts, dir } — сам компилятор и папку пакета (её передаём в процесс выполнения)
function loadTs(candidates) {
  for (const dir of candidates) {
    if (!dir) continue
    const p = path.join(dir, 'lib', 'typescript.js')
    if (!fs.existsSync(p)) continue
    if (!cache.has(dir)) cache.set(dir, require(p))
    return { ts: cache.get(dir), dir }
  }
  return null
}

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
function decodeVLQ(str) {
  const out = []
  let value = 0, shift = 0
  for (const ch of str) {
    const d = B64.indexOf(ch)
    value += (d & 31) << shift
    if (d & 32) { shift += 5; continue }
    out.push(value & 1 ? -(value >> 1) : value >> 1)
    value = 0; shift = 0
  }
  return out
}

// mappings → массив: строка результата (с 1) → строка исходника (с 1)
function lineMapFrom(mappings) {
  const map = []
  let srcLine = 0
  mappings.split(';').forEach((group, genIdx) => {
    let first = null
    for (const seg of group.split(',')) {
      if (!seg) continue
      const f = decodeVLQ(seg)
      if (f.length >= 4) {
        srcLine += f[2]
        if (first === null) first = srcLine
      }
    }
    if (first !== null) map[genIdx + 1] = first + 1
  })
  return map
}

function transpile(ts, code, filename) {
  const out = ts.transpileModule(code, {
    fileName: path.basename(filename),
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      jsx: ts.JsxEmit.React,
      jsxFactory: '__h',
      jsxFragmentFactory: '__F',
      esModuleInterop: true,
      sourceMap: true,
      inlineSources: false,
    },
    reportDiagnostics: false,
  })
  const js = out.outputText.replace(/\/\/# sourceMappingURL=.*$/m, '')
  const map = out.sourceMapText ? lineMapFrom(JSON.parse(out.sourceMapText).mappings) : []
  return { code: js, lineMap: map }
}

// строка результата → строка исходника (ближайшая известная выше)
function mapLine(map, line) {
  if (!map || !map.length) return line
  for (let l = line; l > 0; l--) if (map[l]) return map[l]
  return line
}

module.exports = { loadTs, transpile, mapLine }
