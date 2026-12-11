// Go для Live Compile: строки с //? → значение справа от строки.

// Как запускается:
// собирается вся папка исходника (`go run -overlay=… .`), а не один файл —
// так видны соседние файлы пакета, go.mod и пакеты проекта.

// Где лежит изменённая копия:
// во временной папке системы; флаг -overlay подменяет ею исходный файл только на время сборки.
// В папке проекта ничего не появляется.

// Что меняется в копии:
// после каждой строки с //? вставляется печать значения с номером исходной строки,
// к строке package дописывается импорт fmt под своим именем (номера строк не сдвигаются),
// в конец добавляется функция печати.

const cp = require('child_process')
const fs = require('fs')
const path = require('path')
const os = require('os')

const VALUE_PREFIX = '@@live-compile:'
const CAPTURE_BEGIN_PREFIX = '@@live-compile-begin:'
const CAPTURE_END = '@@live-compile-end'
const SHOW_FUNCTION = '__liveCompileShow'
const FMT_ALIAS = '__liveCompileFmt'

// fmt.Println(…) //? — показывать то, что строка напечатала, а не возвращённые (n, err)
const PRINT_CALL = /^fmt\.(Print|Println|Printf)\s*\(.*\)$/

const MARKER_LINE = /^(\s*)(.*?)\s*\/\/\?\s*$/
const PACKAGE_CLAUSE = /^(\s*package\s+\w+)(.*)$/
const PACKAGE_MAIN = /^\s*package\s+main\b/m
const FUNC_MAIN = /^func\s+main\s*\(\s*\)/m

// x, y := …   x = …   x += …   p.Field = …   m["k"] = …
const LVALUE = String.raw`[A-Za-z_][\w.]*(?:\[[^\]]*\])*`
const ASSIGNMENT = new RegExp(String.raw`^(${LVALUE}(?:\s*,\s*${LVALUE})*)\s*(?::=|[-+*/%&|^]?=|<<=|>>=|&\^=)(?!=)\s*\S`)
// var x = …   var x, y int = …
const VAR_DECLARATION = /^var\s+([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\b/
// x++   x--
const INCREMENT = new RegExp(String.raw`^(${LVALUE})\s*(?:\+\+|--)$`)
// строки, после которых печать вставить нельзя
const STATEMENT_KEYWORD = /^(return|if|else|for|switch|select|case|default|go|defer|func|type|const|import|package|break|continue|goto|fallthrough)\b/
// конец строки не закончен: { ( , оператор — значит, выражение продолжается ниже
const UNFINISHED_LINE = /[{(,+\-*/%&|^<>=.]$/
// } в начале — это закрытие блока, а не выражение
const CLOSING_BRACE = /^}/

// Номер исходной строки → что печатать.
// Возвращает одно из:
// { names } — печать значений после строки;
// { printCall } — строка остаётся, её вывод перехватывается между метками;
// { expression } — строка заменяется печатью выражения;
// { skip: причина }.
function classifyMarkedStatement(statement) {
  if (!statement) return { skip: 'пустая строка перед //?' }
  if (STATEMENT_KEYWORD.test(statement)) return { skip: '//? не ставится на ' + statement.split(/\s/)[0] }
  if (CLOSING_BRACE.test(statement)) return { skip: '//? не ставится на закрывающую }' }
  if (UNFINISHED_LINE.test(statement)) return { skip: '//? на многострочном выражении не поддерживается' }

  const varMatch = statement.match(VAR_DECLARATION)
  const assignmentMatch = statement.match(ASSIGNMENT)
  const incrementMatch = statement.match(INCREMENT)
  const namesText = varMatch ? varMatch[1] : assignmentMatch ? assignmentMatch[1] : incrementMatch ? incrementMatch[1] : null
  if (namesText) {
    const names = namesText.split(',').map((name) => name.trim()).filter((name) => name !== '_')
    return names.length ? { names } : { skip: 'все значения отброшены через _' }
  }
  if (PRINT_CALL.test(statement)) return { printCall: statement }
  return { expression: statement }
}

// исходник → { code, lineMap, skipped }
// lineMap[номер строки копии] = номер строки исходника (с 1)
function instrumentGo(source) {
  const sourceLines = source.split('\n')
  const copyLines = []
  const lineMap = [0]
  const skipped = []
  let fmtImportAdded = false

  sourceLines.forEach((sourceText, index) => {
    const sourceLineNumber = index + 1
    const push = (text) => { copyLines.push(text); lineMap.push(sourceLineNumber) }

    if (!fmtImportAdded) {
      const packageMatch = sourceText.match(PACKAGE_CLAUSE)
      if (packageMatch) {
        push(`${packageMatch[1]}; import ${FMT_ALIAS} "fmt"${packageMatch[2]}`)
        fmtImportAdded = true
        return
      }
    }

    const markerMatch = sourceText.match(MARKER_LINE)
    if (!markerMatch) return push(sourceText)

    const indentation = markerMatch[1]
    const classified = classifyMarkedStatement(markerMatch[2])
    if (classified.skip) {
      skipped.push({ line: sourceLineNumber, reason: classified.skip })
      return push(sourceText)
    }
    // всё в одну строку — номер строки копии совпадает с исходным
    if (classified.printCall)
      return push(`${indentation}${FMT_ALIAS}.Println("${CAPTURE_BEGIN_PREFIX}${sourceLineNumber}"); ${classified.printCall}; ${FMT_ALIAS}.Println("\\n${CAPTURE_END}")`)

    // SHOW(N)(выражение): у возвращённой функции выражение — единственный аргумент,
    // поэтому проходит и функция с несколькими результатами
    if (classified.expression) return push(`${indentation}${SHOW_FUNCTION}(${sourceLineNumber})(${classified.expression})`)
    push(sourceText)
    push(`${indentation}${SHOW_FUNCTION}(${sourceLineNumber})(${classified.names.join(', ')})`)
  })

  copyLines.push(
    '',
    `func ${SHOW_FUNCTION}(line int) func(values ...interface{}) {`,
    '\treturn func(values ...interface{}) {',
    '\t\ttext := ""',
    '\t\tfor index, value := range values {',
    '\t\t\tif index > 0 {',
    '\t\t\t\ttext += ", "',
    '\t\t\t}',
    `\t\t\ttext += ${FMT_ALIAS}.Sprintf("%#v", value)`,
    '\t\t}',
    `\t\t${FMT_ALIAS}.Printf("${VALUE_PREFIX}%d %s\\n", line, text)`,
    '\t}',
    '}',
    ''
  )
  return { code: copyLines.join('\n'), lineMap, skipped, fmtImportAdded }
}

const escapeRegExp = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// main.Point{X:1} → Point{X:1}: внутри своего пакета префикс только мешает
const displayValue = (text) => text.replace(/\bmain\./g, '')

// stderr go → [{ line (строка копии), text }]
// ошибки компиляции: <путь>/main.go:12:5: текст
// паника: panic: текст … <путь>/main.go:12 +0x1c
function parseStderr(stderrText, sourceBaseName) {
  const results = []
  const fileLine = new RegExp(String.raw`(?:^|[\\/\s])${escapeRegExp(sourceBaseName)}:(\d+)(?::\d+)?(?::\s*(.*))?`)
  const stderrLines = stderrText.split('\n')

  const panicIndex = stderrLines.findIndex((text) => text.startsWith('panic:') || text.startsWith('fatal error:'))
  if (panicIndex !== -1) {
    const frame = stderrLines.slice(panicIndex).map((text) => text.match(fileLine)).find(Boolean)
    results.push({ line: frame ? Number(frame[1]) : null, text: stderrLines[panicIndex] })
    return results
  }

  for (const text of stderrLines) {
    const match = text.match(fileLine)
    if (match && match[2] !== undefined) results.push({ line: Number(match[1]), text: match[2] })
  }
  if (!results.length && stderrText.trim()) {
    // ошибка не про этот файл (другой файл пакета, go.mod, нет go) — показываем как есть
    const meaningful = stderrLines.filter((text) => text.trim() && !text.startsWith('#') && !/^exit status \d+$/.test(text))
    results.push({ line: null, text: meaningful.join('  ·  ') || stderrText.trim() })
  }
  return results
}

// Запуск. onResult(sourceLine | null, { text, kind }) — по мере появления; onExit() — в конце.
// Возвращает объект с kill(), как у дочернего процесса.
function runGo({ source, sourcePath, isUntitled, goBinary, timeoutMs }, onResult, onExit) {
  if (!PACKAGE_MAIN.test(source)) {
    onResult(1, { text: 'Live Compile для Go: нужен package main', kind: 'error' })
    onExit()
    return { kill() {} }
  }
  if (isUntitled && !FUNC_MAIN.test(source)) {
    onResult(1, { text: 'Live Compile для Go: нужна func main()', kind: 'error' })
    onExit()
    return { kill() {} }
  }

  const { code, lineMap, skipped } = instrumentGo(source)
  for (const skip of skipped) onResult(skip.line, { text: skip.reason, kind: 'warn' })
  const sourceLineOf = (copyLine) => lineMap[copyLine] || null

  const workDirectory = fs.mkdtempSync(path.join(os.tmpdir(), 'live-compile-go-'))
  // копия с тем же именем, что исходник: go в ошибках пишет то путь исходника, то путь копии —
  // по одинаковому имени строка находится в обоих случаях
  const copyBaseName = isUntitled ? 'main.go' : path.basename(sourcePath)
  const copyPath = path.join(workDirectory, copyBaseName)
  fs.writeFileSync(copyPath, code)

  // несохранённый файл: пакета нет, запускаем одну копию
  // сохранённый: вся папка исходника, исходный файл подменён копией
  let runArguments
  let runDirectory
  if (isUntitled) {
    runArguments = ['run', copyPath]
    runDirectory = workDirectory
  } else {
    const overlayPath = path.join(workDirectory, 'overlay.json')
    fs.writeFileSync(overlayPath, JSON.stringify({ Replace: { [sourcePath]: copyPath } }))
    runArguments = ['run', '-overlay=' + overlayPath, '.']
    runDirectory = path.dirname(sourcePath)
  }

  // detached — свой процесс-группа: go run запускает собранную программу отдельным процессом,
  // и при остановке убить нужно обоих
  const child = cp.spawn(goBinary, runArguments, { cwd: runDirectory, detached: true, stdio: ['ignore', 'pipe', 'pipe'] })
  let finished = false
  let stdoutRest = ''
  let stderrText = ''
  // строка исходника, чей вывод сейчас перехватывается (fmt.Println … //?), иначе null
  let captureLine = null

  child.stdout.on('data', (chunk) => {
    const lines = (stdoutRest + chunk).split('\n')
    stdoutRest = lines.pop()
    for (const text of lines) {
      if (text.startsWith(CAPTURE_BEGIN_PREFIX)) { captureLine = Number(text.slice(CAPTURE_BEGIN_PREFIX.length)); continue }
      if (text === CAPTURE_END) { captureLine = null; continue }
      if (captureLine !== null) {
        if (text !== '') onResult(captureLine, { text, kind: 'log' })
        continue
      }
      if (!text.startsWith(VALUE_PREFIX)) continue
      const spaceIndex = text.indexOf(' ')
      onResult(Number(text.slice(VALUE_PREFIX.length, spaceIndex)), { text: displayValue(text.slice(spaceIndex + 1)), kind: 'value' })
    }
  })
  child.stderr.on('data', (chunk) => { stderrText += chunk })

  const killGroup = () => { try { process.kill(-child.pid, 'SIGKILL') } catch {} }
  const timeoutTimer = setTimeout(() => {
    killGroup()
    onResult(null, { text: `Live Compile: остановлено через ${timeoutMs} мс (liveCompile.goTimeoutMs)`, kind: 'warn' })
  }, timeoutMs)

  const finish = () => {
    if (finished) return
    finished = true
    clearTimeout(timeoutTimer)
    for (const error of parseStderr(stderrText.split(workDirectory + path.sep).join(''), copyBaseName))
      onResult(error.line === null ? null : sourceLineOf(error.line), { text: error.text, kind: 'error' })
    fs.rmSync(workDirectory, { recursive: true, force: true })
    onExit()
  }
  child.on('error', (error) => {
    stderrText += `Не удалось запустить ${goBinary}: ${error.message}. Укажи путь в настройке liveCompile.goPath`
    finish()
  })
  child.on('close', finish)

  return { kill() { clearTimeout(timeoutTimer); finished = true; killGroup(); fs.rmSync(workDirectory, { recursive: true, force: true }) } }
}

// приложение, открытое из Dock, не видит PATH из терминала — go от Homebrew там не найдётся
const GO_CANDIDATES = ['/opt/homebrew/bin/go', '/usr/local/go/bin/go', '/usr/local/bin/go']
function findGo(configuredPath) {
  if (configuredPath) return configuredPath
  return GO_CANDIDATES.find((candidate) => fs.existsSync(candidate)) || 'go'
}

module.exports = { runGo, findGo, instrumentGo, parseStderr }
