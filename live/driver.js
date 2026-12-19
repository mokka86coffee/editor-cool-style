// Beacon live: runs one saved file the way the Live Compile extension does, without VS Code.
// It reads one JSON request on standard input ({ file, root, timeoutMs }) and writes one JSON
// object per line: { type: 'value', line, text, kind, full } for everything shown next to a line,
// { type: 'tests', pass, fail }, { type: 'jest-start' }, { type: 'jest', items, summary }, { type: 'done' }.
// What stopped the start itself is not a line's value but one { type: 'fault', code, sec?, text }: code nomain / nofunc (Go
// without package main / func main), nogo (go would not start), notsc (no TypeScript compiler), timeout (sec: the limit hit).
// The modules next to this file are the extension's own, unchanged.
const cp = require('child_process')
const fs = require('fs')
const path = require('path')
const { instrument } = require('./instrument')
const { loadTs, transpile, mapLine } = require('./transpile')
const { TEST_FILE, findJest, runJest } = require('./jest-runner')
const { hoistJestMocks } = require('./hoist')
const { runGo, findGo } = require('./go-runner')

const out = (m) => process.stdout.write(JSON.stringify(m) + '\n')
const kills = [] // everything started here is stopped with it
const stop = () => { for (const k of kills.splice(0)) { try { k() } catch {} } }
for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => { stop(); process.exit(0) })

// walk up from the file: the nearest folder that has the wanted thing in node_modules
function up(file, rel) {
  for (let dir = path.dirname(file); ; ) {
    const p = path.join(dir, rel)
    if (fs.existsSync(p)) return { dir, p }
    const parent = path.dirname(dir)
    if (parent === dir) return null
    dir = parent
  }
}

// the TypeScript compiler: the project's own, else the one an installed editor ships with
function findTs(file) {
  const own = up(file, path.join('node_modules', 'typescript'))
  const apps = process.platform === 'darwin'
    ? ['/Applications/Visual Studio Code.app/Contents/Resources/app', '/Applications/Cursor.app/Contents/Resources/app']
    : process.platform === 'win32'
      ? [path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Microsoft VS Code', 'resources', 'app'), path.join(process.env.LOCALAPPDATA || '', 'Programs', 'cursor', 'resources', 'app')]
      : ['/usr/share/code/resources/app', '/opt/visual-studio-code/resources/app']
  return loadTs([process.env.BEACON_TYPESCRIPT, own && own.p, ...apps.map((a) => path.join(a, 'extensions', 'node_modules', 'typescript'))].filter(Boolean))
}

function main({ file, root, timeoutMs }) {
  const source = fs.readFileSync(file, 'utf8')
  const lastLine = source.split('\n').length
  const ext = path.extname(file).toLowerCase()
  const isGo = ext === '.go'
  const isTs = ['.ts', '.tsx', '.jsx', '.mts', '.cts'].includes(ext)
  const emit = (line, item) => out({ type: 'value', line: Math.min(Math.max(line || 1, 1), lastLine), text: String(item.text), kind: item.kind, full: item.full })
  // one fault per run; after it nothing more of the start is shown (a cut run's leftovers would only repeat it)
  let faulted = false
  const fault = (code, text, sec) => { if (faulted) return; faulted = true; out({ type: 'fault', code, ...(sec ? { sec } : {}), text: String(text) }) }
  // the Go runner (the extension's, unchanged) says its start errors as values: only those exact messages, with their own line and kind,
  // are taken for a fault — the program's output (kind value/log, or its stderr joined with other lines) never is
  const GO_MS = 30000
  const goEmit = (line, item) => {
    const t = String(item.text)
    if (faulted && line == null) return                                       // what a cut run left in stderr (signal: killed)
    if (line === 1 && item.kind === 'error' && t === 'Live Compile для Go: нужен package main') return fault('nomain', t)
    if (line === 1 && item.kind === 'error' && t === 'Live Compile для Go: нужна func main()') return fault('nofunc', t)
    if (line == null && item.kind === 'warn' && t === `Live Compile: остановлено через ${GO_MS} мс (liveCompile.goTimeoutMs)`) return fault('timeout', t, GO_MS / 1000)
    if (line == null && item.kind === 'error' && /^Не удалось запустить [^\n]*\. Укажи путь в настройке liveCompile\.goPath$/.test(t)) return fault('nogo', t)
    emit(line, item)
  }
  let open = 1
  const finish = () => { if (--open === 0) { out({ type: 'done' }); process.exit(0) } }

  if (isGo) {
    const h = runGo({ source, sourcePath: file, isUntitled: false, goBinary: findGo(process.env.BEACON_GO || ''), timeoutMs: GO_MS }, goEmit, finish)
    kills.push(() => h.kill())
    return
  }

  // a test file in a project that has Jest: the real Jest too, its marks replace the built-in ones
  const jest = TEST_FILE.test(file) && (fs.existsSync(path.join(root, 'node_modules', 'jest')) ? { dir: root } : up(file, path.join('node_modules', 'jest')))
  const jestBin = jest && findJest(jest.dir)
  if (jestBin) {
    open++
    out({ type: 'jest-start' })
    const stopJest = runJest({ file, root: jest.dir, jestBin, execPath: process.execPath, timeoutMs: 120000, extraArgs: [] }, (items, summary) => {
      out({ type: 'jest', items: items.filter((it) => it.kind !== 'log' && it.kind !== 'value').map((it) => ({ ...it, line: Math.min(Math.max(it.line, 1), lastLine) })), summary })
      finish()
    })
    kills.push(stopJest)
  }

  let prepared
  try {
    const found = findTs(file) // needed for plain JS too: files it imports may be TypeScript
    let src = source
    if (found) src = hoistJestMocks(found.ts, src, file) // jest.mock goes above the imports, as in Jest
    // a plain .js goes through the compiler too when there is one, as the files it imports do (runtime.js):
    // React projects keep JSX in .js, and node alone stops at the first '<' before any line is run
    const viaTs = isTs || (ext === '.js' && !!found)
    const code = instrument(src, { ts: viaTs })
    if (!viaTs) prepared = { code, lineMap: null, tsDir: found && found.dir }
    else {
      if (!found) { const e = new Error('Не найден компилятор TypeScript: поставьте typescript в проект (npm i -D typescript)'); e.code = 'notsc'; throw e }
      prepared = { ...transpile(found.ts, code, file), tsDir: found.dir }
    }
  } catch (e) {
    if (e.code === 'notsc') fault('notsc', e.message); else emit(1, { text: e.message, kind: 'error' })
    return finish()
  }
  const { code, lineMap, tsDir } = prepared
  const child = cp.fork(path.join(__dirname, 'runtime.js'), [], { cwd: path.dirname(file), stdio: ['ignore', 'ignore', 'ignore', 'ipc'], execArgv: ['--require', path.join(__dirname, 'browser-shim.js')] })   // browser code must be importable: window, document and friends are there before the file runs
  // An endless loop must not hang the editor, but a file that pulls in half the project needs time: every imported
  // .ts/.tsx is compiled on the way. So the limit is generous, and when it is hit the reason is said, not hidden.
  const limit = timeoutMs || 15000, t0 = Date.now()
  let finished = false, synced = false, idle = null
  const stop = () => { try { child.kill() } catch {} }
  const killTimer = setTimeout(() => {
    if (!synced) fault('timeout', `остановлено через ${Math.round(limit / 1000)} с: файл не успел выполниться (очень тяжёлые импорты или бесконечный цикл)`, Math.round(limit / 1000))
    stop()
  }, limit)
  kills.push(stop)
  // the runner says when the file itself is through; what is still printed after that (timers, promises) gets a short
  // quiet period, then the process is ended instead of being left to the limit
  const settle = (ms) => { clearTimeout(idle); idle = setTimeout(stop, ms) }
  child.on('message', (m) => {
    if (m.type === 'value') { emit(m.orig ? m.line : mapLine(lineMap, m.line), m); if (synced) settle(400) }
    else if (m.type === 'tests') { out({ type: 'tests', pass: m.pass, fail: m.fail }); if (synced) settle(400) }
    else if (m.type === 'sync-done') { synced = true; settle(Date.now() - t0 > 3000 ? 300 : 600) }
  })
  child.on('exit', () => { if (finished) return; finished = true; clearTimeout(killTimer); clearTimeout(idle); finish() })
  child.send({ code, filename: file, tsDir, root, webpackConfig: '' })
}

let input = ''
process.stdin.setEncoding('utf8')
process.stdin.on('data', (d) => { input += d }).on('end', () => {
  try { main(JSON.parse(input)) } catch (e) { out({ type: 'value', line: 1, text: String(e && e.message || e), kind: 'error' }); out({ type: 'done' }); process.exit(0) }
})
