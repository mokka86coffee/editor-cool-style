// Запуск настоящего Jest проекта на одном тестовом файле и разбор результата по строкам.
const cp = require('child_process')
const fs = require('fs')
const os = require('os')
const path = require('path')

const TEST_FILE = /\.(test|spec)\.[cm]?[jt]sx?$/

function findJest(root) {
  for (const rel of ['node_modules/jest/bin/jest.js', 'node_modules/jest-cli/bin/jest.js']) {
    const p = path.join(root, rel)
    if (fs.existsSync(p)) return p
  }
  return null
}

const stripAnsi = (s) => String(s || '').replace(/\u001b\[[0-9;]*m/g, '')
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// строка в нашем файле по стеку: «(app/x.test.ts:23:34)» или полный путь
function lineIn(text, file, root) {
  const rel = path.relative(root, file)
  const m = stripAnsi(text).match(new RegExp('(?:' + escapeRe(file) + '|' + escapeRe(rel) + '):(\\d+):\\d+'))
  return m ? Number(m[1]) : 0
}

// полное сообщение без стека — для всплывашки
function fullMessage(msg) {
  return stripAnsi(msg).split('\n').filter((l) => !/^\s+at /.test(l)).join('\n').replace(/^Error:\s*/, '').trim()
}

// коротко для строки: матчер + суть (Expected/Received в одну строку)
function shortMessage(msg) {
  const lines = fullMessage(msg).split('\n').map((l) => l.trim()).filter(Boolean)
  const head = lines[0] || ''
  const exp = lines.find((l) => /^Expected/.test(l))
  const rec = lines.find((l) => /^Received/.test(l))
  let tail = ''
  if (exp && rec) tail = `${exp}  ${rec}`
  else tail = lines.slice(1, 3).join('  ')
  return (head + (tail ? ' — ' + tail : '') + '  (наведи — полный diff)').slice(0, 300)
}

// console.log из Jest приходит в stderr блоками:
//   console.log
//     текст
//
//       at Object.<anonymous> (app/x.test.ts:5:11)
function parseConsole(stderr, file, root) {
  const out = []
  const re = /^\s*console\.(log|info|warn|error|debug)\n([\s\S]*?)\n\s*\n\s+at .*?:(\d+):\d+\)?$/gm
  const text = stripAnsi(stderr)
  const rel = path.relative(root, file)
  for (const m of text.matchAll(re)) {
    const block = m[0]
    if (!block.includes(rel) && !block.includes(file)) continue
    const body = m[2].split('\n').map((l) => l.replace(/^ {4}/, '')).join(' ').trim()
    out.push({ line: Number(m[3]), text: body, kind: m[1] === 'error' || m[1] === 'warn' ? m[1] : 'log' })
  }
  return out
}

/**
 * Запускает Jest. onResult(items, summary) — items: [{line, text, kind}]
 * Возвращает функцию остановки.
 */
function runJest({ file, root, jestBin, execPath, timeoutMs, extraArgs = [] }, onResult) {
  const outFile = path.join(os.tmpdir(), `live-compile-jest-${process.pid}-${Date.now()}.json`)
  let stderr = ''
  const child = cp.fork(
    jestBin,
    [file, '--json', '--testLocationInResults', '--outputFile', outFile, '--runInBand', '--watchAll=false', '--runTestsByPath', ...extraArgs],
    { cwd: root, execPath, env: { ...process.env, ELECTRON_RUN_AS_NODE: '1', FORCE_COLOR: '0' }, stdio: ['ignore', 'ignore', 'pipe', 'ipc'] }
  )
  child.stderr.on('data', (d) => (stderr += d))
  const timer = setTimeout(() => child.kill(), timeoutMs)

  child.on('exit', () => {
    clearTimeout(timer)
    const items = []
    let summary = null
    try {
      const data = JSON.parse(fs.readFileSync(outFile, 'utf8'))
      const res = data.testResults && data.testResults[0]
      if (res) {
        let pass = 0, fail = 0
        for (const a of res.assertionResults || []) {
          const line = (a.location && a.location.line) || 1
          if (a.status === 'passed') { pass++; items.push({ line, text: `✓ ${a.ancestorTitles.concat(a.title).join(' › ')}`, kind: 'pass' }) }
          else if (a.status === 'failed') {
            fail++
            const msg = a.failureMessages.join('\n')
            const full = fullMessage(msg)
            items.push({ line, text: `✗ ${a.ancestorTitles.concat(a.title).join(' › ')}`, kind: 'fail', full })
            const at = lineIn(msg, file, root)
            items.push({ line: at || line, text: `✗ ${shortMessage(msg)}`, kind: 'fail', full })
          } else if (a.status === 'pending' || a.status === 'todo') {
            items.push({ line, text: `○ ${a.title} (пропущен)`, kind: 'warn' })
          }
        }
        // упал весь файл: синтаксис, не найден модуль и т.п.
        if (!(res.assertionResults || []).length && res.message) {
          items.push({ line: lineIn(res.message, file, root) || 1, text: shortMessage(res.message), kind: 'error', full: fullMessage(res.message) })
          fail++
        }
        summary = { pass, fail }
      }
    } catch {
      const msg = stripAnsi(stderr).trim().split('\n').slice(-3).join(' ')
      items.push({ line: 1, text: 'Jest не отработал: ' + (msg || 'нет вывода (таймаут?)'), kind: 'error' })
    }
    for (const c of parseConsole(stderr, file, root)) items.push(c)
    try { fs.unlinkSync(outFile) } catch {}
    onResult(items, summary)
  })
  return () => { clearTimeout(timer); try { child.kill() } catch {} }
}

module.exports = { TEST_FILE, findJest, runJest, parseConsole, shortMessage, fullMessage, lineIn }
