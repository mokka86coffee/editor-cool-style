// Beacon live: runs one saved file the way the Live Compile extension does, without VS Code.
// It reads one JSON request on standard input ({ file, root, timeoutMs }) and writes one JSON
// object per line: { type: 'value', line, text, kind, full } for everything shown next to a line,
// { type: 'tests', pass, fail }, { type: 'jest-start' }, { type: 'jest', items, summary }, { type: 'done' }.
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
  let open = 1
  const finish = () => { if (--open === 0) { out({ type: 'done' }); process.exit(0) } }

  if (isGo) {
    const h = runGo({ source, sourcePath: file, isUntitled: false, goBinary: findGo(process.env.BEACON_GO || ''), timeoutMs: 30000 }, emit, finish)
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
    const code = instrument(src, { ts: isTs })
    if (!isTs) prepared = { code, lineMap: null, tsDir: found && found.dir }
    else {
      if (!found) throw new Error('Не найден компилятор TypeScript: поставьте typescript в проект (npm i -D typescript)')
      prepared = { ...transpile(found.ts, code, file), tsDir: found.dir }
    }
  } catch (e) {
    emit(1, { text: e.message, kind: 'error' })
    return finish()
  }
  const { code, lineMap, tsDir } = prepared
  const child = cp.fork(path.join(__dirname, 'runtime.js'), [], { cwd: path.dirname(file), stdio: ['ignore', 'ignore', 'ignore', 'ipc'] })
  const killTimer = setTimeout(() => { try { child.kill() } catch {} }, timeoutMs || 5000) // an endless loop must not hang the editor
  kills.push(() => child.kill())
  child.on('message', (m) => {
    if (m.type === 'value') emit(m.orig ? m.line : mapLine(lineMap, m.line), m)
    else if (m.type === 'tests') out({ type: 'tests', pass: m.pass, fail: m.fail })
  })
  child.on('exit', () => { clearTimeout(killTimer); finish() })
  child.send({ code, filename: file, tsDir, root, webpackConfig: '' })
}

let input = ''
process.stdin.setEncoding('utf8')
process.stdin.on('data', (d) => { input += d }).on('end', () => {
  try { main(JSON.parse(input)) } catch (e) { out({ type: 'value', line: 1, text: String(e && e.message || e), kind: 'error' }); out({ type: 'done' }); process.exit(0) }
})
