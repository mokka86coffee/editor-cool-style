// Запускается в отдельном процессе. Получает код, выполняет, шлёт результаты по строкам.
const vm = require('vm')
const fs = require('fs')
const util = require('util')
const path = require('path')
const Module = require('module')

const MAX = 300
let file = ''

const fmt = (args) => {
  const s = args.map((a) => (typeof a === 'string' ? a : util.inspect(a, { depth: 3, breakLength: Infinity, colors: false }))).join(' ')
  return s.length > MAX ? s.slice(0, MAX) + '…' : s
}

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const lineFromStack = (stack) => {
  if (!stack) return 0
  const m = String(stack).match(new RegExp(escapeRe(file) + ':(\\d+)'))
  return m ? Number(m[1]) : 0
}
const send = (msg) => { try { process.send(msg) } catch {} }

for (const kind of ['log', 'info', 'warn', 'error', 'debug']) {
  console[kind] = (...args) => {
    const line = lineFromStack(new Error().stack)
    send({ type: 'value', line, text: fmt(args), kind: kind === 'error' || kind === 'warn' ? kind : 'log' })
  }
}

// полный стек — во всплывашку: видно, в каком файле и на какой строке реально упало
const cleanStack = (e) => String((e && e.stack) || e).split('\n')
  .filter((l) => !l.includes(__filename) && !l.includes('node:internal')).join('\n')

const reportError = (err) => {
  const e = err instanceof Error ? err : new Error(String(err))
  send({ type: 'value', line: lineFromStack(e.stack), text: `${e.name}: ${e.message}`, kind: 'error', full: cleanStack(e) })
}
process.on('uncaughtException', reportError)
process.on('unhandledRejection', reportError)


// --- jest: fn, spyOn, mock (с «поднятием» через ленивый прокси модуля) ---
const allMocks = new Set()
function fn(impl) {
  let impls = []
  let base = impl
  const mock = function (...args) {
    mock.mock.calls.push(args)
    mock.mock.instances.push(this)
    const f = impls.length ? impls.shift() : base
    try {
      const value = f ? f.apply(this, args) : undefined
      mock.mock.results.push({ type: 'return', value })
      return value
    } catch (e) {
      mock.mock.results.push({ type: 'throw', value: e })
      throw e
    }
  }
  mock._isMock = true
  mock.mock = { calls: [], results: [], instances: [] }
  mock.mockImplementation = (f) => ((base = f), mock)
  mock.mockImplementationOnce = (f) => (impls.push(f), mock)
  mock.mockReturnValue = (v) => mock.mockImplementation(() => v)
  mock.mockReturnValueOnce = (v) => mock.mockImplementationOnce(() => v)
  mock.mockResolvedValue = (v) => mock.mockImplementation(() => Promise.resolve(v))
  mock.mockRejectedValue = (v) => mock.mockImplementation(() => Promise.reject(v))
  mock.mockClear = () => ((mock.mock = { calls: [], results: [], instances: [] }), mock)
  mock.mockReset = () => (mock.mockClear(), (impls = []), (base = undefined), mock)
  allMocks.add(mock)
  return mock
}

const mockRegistry = new Map() // файл → { factory | null(автомок) }
const mockProxies = new Map()
let bypassMocks = false

function automock(real) {
  const out = {}
  for (const k of Object.keys(real || {})) out[k] = typeof real[k] === 'function' ? fn() : real[k]
  if (real && real.__esModule) out.__esModule = true
  return out
}

function mockProxy(file, real) {
  if (mockProxies.has(file)) return mockProxies.get(file)
  let made = false, value
  const source = () => {
    const entry = mockRegistry.get(file)
    if (!entry) return real
    if (!made) { value = entry.factory ? entry.factory() : automock(real); made = true }
    return value
  }
  const p = new Proxy({}, {
    get: (_, k) => (k === '__esModule' ? !!((real && real.__esModule) || (source() && source().__esModule)) : source()[k]),
    has: (_, k) => k in source(),
    ownKeys: () => Reflect.ownKeys(source()),
    getOwnPropertyDescriptor: (_, k) => (k in source() ? { value: source()[k], enumerable: true, configurable: true, writable: true } : undefined),
  })
  mockProxies.set(file, p)
  return p
}

const factoryCache = new Map()
function installMockLoader(mockedFiles) {
  const origLoad = Module._load
  Module._load = function (request, parent, isMain) {
    if (bypassMocks) return origLoad.apply(this, arguments)
    let file
    try { file = Module._resolveFilename(request, parent, isMain) } catch { return origLoad.apply(this, arguments) }
    const entry = mockRegistry.get(file)
    // мок с фабрикой — как в Jest: настоящий модуль НЕ загружается вовсе
    if (entry && entry.factory) {
      if (!factoryCache.has(file)) factoryCache.set(file, entry.factory())
      return factoryCache.get(file)
    }
    const real = origLoad.apply(this, arguments)
    // автомок (jest.mock без фабрики) или мок, объявленный позже импорта, — через ленивую заглушку
    return entry || mockedFiles.has(file) ? mockProxy(file, real) : real
  }
}

function makeJest(req) {
  const jest = {
    fn,
    spyOn(obj, key) {
      const orig = obj[key]
      const m = fn(function (...a) { return orig.apply(this, a) })
      m.mockRestore = () => { obj[key] = orig }
      obj[key] = m
      return m
    },
    mock(request, factory) {
      let file
      try { file = req.resolve(request) } catch { file = request }
      mockRegistry.set(file, { factory: factory || null })
      return jest
    },
    unmock(request) { try { mockRegistry.delete(req.resolve(request)) } catch {} return jest },
    requireActual(request) { bypassMocks = true; try { return req(request) } finally { bypassMocks = false } },
    clearAllMocks() { allMocks.forEach((m) => m.mockClear()); return jest },
    resetAllMocks() { allMocks.forEach((m) => m.mockReset()); return jest },
    restoreAllMocks() { allMocks.forEach((m) => m.mockRestore && m.mockRestore()); return jest },
    isMockFunction: (f) => !!(f && f._isMock),
  }
  return jest
}

// --- мини-тесты: test / it / describe / expect ---
const tests = []
let prefix = []
const hooks = { beforeEach: [], afterEach: [], beforeAll: [], afterAll: [] }
const addHook = (kind) => (f) => hooks[kind].push(f)
const callerLine = () => lineFromStack(new Error().stack)
const test = (name, fn) => tests.push({ name: [...prefix, name].join(' › '), fn, line: callerLine() })
const describe = (name, fn) => { prefix.push(name); try { fn() } finally { prefix.pop() } }

class AssertError extends Error {}
const show = (v) => util.inspect(v, { depth: 3, breakLength: Infinity })
const expect = (actual) => {
  const fail = (msg) => { throw new AssertError(msg) }
  const m = {
    toBe: (exp) => Object.is(actual, exp) || fail(`ожидалось ${show(exp)}, получено ${show(actual)}`),
    toEqual: (exp) => util.isDeepStrictEqual(actual, exp) || fail(`ожидалось ${show(exp)}, получено ${show(actual)}`),
    toBeTruthy: () => !!actual || fail(`ожидалось truthy, получено ${show(actual)}`),
    toBeFalsy: () => !actual || fail(`ожидалось falsy, получено ${show(actual)}`),
    toContain: (x) => (actual != null && actual.includes(x)) || fail(`${show(actual)} не содержит ${show(x)}`),
    toBeNull: () => actual === null || fail(`ожидалось null, получено ${show(actual)}`),
    toBeUndefined: () => actual === undefined || fail(`ожидалось undefined, получено ${show(actual)}`),
    toBeDefined: () => actual !== undefined || fail('ожидалось значение, получено undefined'),
    toHaveLength: (n) => (actual != null && actual.length === n) || fail(`длина ${actual && actual.length}, ожидалась ${n}`),
    toBeGreaterThan: (n) => actual > n || fail(`${show(actual)} не больше ${n}`),
    toBeLessThan: (n) => actual < n || fail(`${show(actual)} не меньше ${n}`),
    toMatchObject: (exp) => {
      const sub = (a, e) => e && typeof e === 'object' ? a && typeof a === 'object' && Object.keys(e).every((k) => sub(a[k], e[k])) : util.isDeepStrictEqual(a, e)
      return sub(actual, exp) || fail(`${show(actual)} не содержит ${show(exp)}`)
    },
    toHaveBeenCalled: () => (actual && actual._isMock && actual.mock.calls.length > 0) || fail('мок ни разу не вызван'),
    toHaveBeenCalledTimes: (n) => (actual && actual.mock && actual.mock.calls.length === n) || fail(`вызван ${actual && actual.mock ? actual.mock.calls.length : '?'} раз, ожидалось ${n}`),
    toHaveBeenCalledWith: (...args) => (actual && actual.mock && actual.mock.calls.some((c) => util.isDeepStrictEqual(c, args))) ||
      fail(`ни один вызов не совпал с ${show(args)}. Вызовы: ${actual && actual.mock ? show(actual.mock.calls) : 'не мок'}`),
    toHaveBeenLastCalledWith: (...args) => (actual && actual.mock && util.isDeepStrictEqual(actual.mock.calls[actual.mock.calls.length - 1], args)) ||
      fail(`последний вызов ${actual && actual.mock ? show(actual.mock.calls[actual.mock.calls.length - 1]) : '?'}, ожидалось ${show(args)}`),
    toThrow: (msg) => {
      try { actual() } catch (e) {
        if (msg === undefined || String(e && e.message).includes(msg)) return true
        return fail(`ошибка «${e && e.message}», ожидалась с «${msg}»`)
      }
      return fail('функция не бросила ошибку')
    },
  }
  m.not = Object.fromEntries(Object.entries(m).map(([k, f]) => [k, (...a) => {
    let ok = false
    try { f(...a); ok = true } catch (e) { if (!(e instanceof AssertError)) throw e }
    if (ok) fail(`not.${k}(${a.map(show).join(', ')}) — но совпало`)
    return true
  }]))
  return m
}

const runTests = async () => {
  if (!tests.length) return
  let pass = 0
  for (const h of hooks.beforeAll) await h()
  for (const t of tests) {
    try {
      for (const h of hooks.beforeEach) await h()
      await t.fn()
      for (const h of hooks.afterEach) await h()
      pass++
      send({ type: 'value', line: t.line, text: `✓ ${t.name}`, kind: 'pass' })
    } catch (e) {
      const full = cleanStack(e)
      send({ type: 'value', line: t.line, text: `✗ ${t.name} — ${e && e.message}`, kind: 'fail', full })
      const at = lineFromStack(e && e.stack)
      if (at && at !== t.line) send({ type: 'value', line: at, text: `✗ ${e && e.message}`, kind: 'fail', full })
    }
  }
  for (const h of hooks.afterAll) { try { await h() } catch (e) { reportError(e) } }
  send({ type: 'tests', pass, fail: tests.length - pass })
}


// --- импорт файлов проекта: .ts/.tsx/.jsx и .js с import транспилируются на лету ---
const ASSETS = ['.css', '.scss', '.sass', '.less', '.svg', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.woff', '.woff2', '.ttf']

function stripJsonComments(text) {
  return text.replace(/("(?:\\.|[^"\\])*")|\/\/.*$|\/\*[\s\S]*?\*\//gm, (m, str) => str || '').replace(/,(\s*[}\]])/g, '$1')
}

function readPaths(root) {
  for (const name of ['tsconfig.json', 'jsconfig.json']) {
    try {
      const cfg = JSON.parse(stripJsonComments(fs.readFileSync(path.join(root, name), 'utf8')))
      const o = cfg.compilerOptions || {}
      return { baseUrl: o.baseUrl ? path.resolve(root, o.baseUrl) : root, paths: o.paths || {} }
    } catch {}
  }
  return { baseUrl: root, paths: {} }
}

// webpack: resolve.alias и resolve.modules. Конфиг выполняется один раз и кешируется по времени изменения
function readWebpack(root, configPath) {
  const os = require('os')
  const candidates = [configPath, 'webpack.config.js', 'webpack.config.cjs', 'config/webpack.config.js', 'webpack/webpack.config.js', 'webpack.dev.js', 'webpack.common.js']
  for (const c of candidates) {
    if (!c) continue
    const file = path.resolve(root, c)
    let stat
    try { stat = fs.statSync(file) } catch { continue }
    const cacheFile = path.join(os.tmpdir(), 'live-compile-webpack-' + Buffer.from(file).toString('hex').slice(-32) + '.json')
    try {
      const c = JSON.parse(fs.readFileSync(cacheFile, 'utf8'))
      if (c.mtime === stat.mtimeMs) return c.resolve
    } catch {}
    let resolve = { alias: {}, modules: [] }
    try {
      let cfg = require(file)
      if (cfg && cfg.default) cfg = cfg.default
      if (typeof cfg === 'function') cfg = cfg({}, { mode: 'development' })
      if (Array.isArray(cfg)) cfg = cfg[0]
      const r = (cfg && cfg.resolve) || {}
      let alias = r.alias || {}
      if (Array.isArray(alias)) alias = Object.fromEntries(alias.map((a) => [a.name, a.alias]))
      for (const [k, v] of Object.entries(alias)) if (typeof v === 'string' || Array.isArray(v)) resolve.alias[k] = v
      resolve.modules = (r.modules || []).filter((m) => m !== 'node_modules').map((m) => path.resolve(path.dirname(file), m))
    } catch {}
    try { fs.writeFileSync(cacheFile, JSON.stringify({ mtime: stat.mtimeMs, resolve })) } catch {}
    return resolve
  }
  return { alias: {}, modules: [] }
}

// ---- окружение проекта, как у Jest: setupFiles из его конфига + общий window.vendors ----
const JEST_CONFIGS = ['jest.config.js', 'jest.config.cjs', 'jest.config.ts', 'jest.config.json']

// конфиг Jest проекта (jest.config.* или поле "jest" в package.json); async-конфиги пропускаем
function readJestConfig(root) {
  for (const name of JEST_CONFIGS) {
    const file = path.join(root, name)
    if (!fs.existsSync(file)) continue
    try {
      let cfg = require(file)
      if (cfg && cfg.default) cfg = cfg.default
      if (typeof cfg === 'function') cfg = cfg()
      if (cfg && typeof cfg.then === 'function') return null
      return { cfg: cfg || {}, dir: root }
    } catch (e) {
      return { error: `${name}: ${e.message}` }
    }
  }
  try {
    const pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'))
    if (pkg.jest) return { cfg: pkg.jest, dir: root }
  } catch {}
  return null
}

// setupFiles выполняются до кода — там проекты обычно готовят глобалы (window.vendors, полифилы)
function runJestSetupFiles(root) {
  const found = readJestConfig(root)
  if (!found) return
  if (found.error) return send({ type: 'value', line: 1, text: `jest config: ${found.error}`, kind: 'warn' })
  const rootDir = found.cfg.rootDir ? path.resolve(found.dir, found.cfg.rootDir) : found.dir
  const rootReq = Module.createRequire(path.join(rootDir, 'package.json'))
  for (const entry of found.cfg.setupFiles || []) {
    const target = entry.replace(/<rootDir>/g, rootDir)
    try {
      rootReq(target.startsWith('.') ? path.resolve(rootDir, target) : target)
    } catch (e) {
      send({ type: 'value', line: 1, text: `setupFiles ${entry}: ${e.message}`, kind: 'warn' })
    }
  }
}

// микрофронтенды берут общие библиотеки из window.vendors, который в браузере создаёт хост-приложение.
// Если проект сам его не создал — отдаём любую библиотеку обычным require из проекта: vendors.tslib → require('tslib')
function installVendorsShim(root) {
  const rootReq = Module.createRequire(path.join(root, 'package.json'))
  const cache = {}
  const vendors = new Proxy(cache, {
    get(target, name) {
      if (typeof name !== 'string') return undefined
      if (!(name in target)) {
        try { target[name] = rootReq(name) } catch { return undefined }
      }
      return target[name]
    },
  })
  if (globalThis.vendors === undefined) globalThis.vendors = vendors
  const win = globalThis.window
  if (win && typeof win === 'object' && win.vendors === undefined) win.vendors = vendors
}

// moduleNameMapper из конфига Jest: регулярка → путь ($1, <rootDir>), строка или массив вариантов.
// Ставится поверх остальных правил разрешения — как в Jest, маппер применяется первым
function installModuleNameMapper(root) {
  const found = readJestConfig(root)
  const mapper = found && found.cfg && found.cfg.moduleNameMapper
  if (!mapper) return
  const rootDir = found.cfg.rootDir ? path.resolve(found.dir, found.cfg.rootDir) : found.dir
  const rules = []
  for (const [pattern, to] of Object.entries(mapper)) {
    try { rules.push({ re: new RegExp(pattern), targets: [].concat(to) }) } catch {
      send({ type: 'value', line: 1, text: `moduleNameMapper: неверная регулярка ${pattern}`, kind: 'warn' })
    }
  }
  // заменённый путь разрешаем от корня проекта предыдущим резолвером — без повторного прохода через маппер
  const rootParent = new Module(path.join(rootDir, 'package.json'))
  rootParent.filename = rootParent.id
  rootParent.paths = Module._nodeModulePaths(rootDir)
  const prev = Module._resolveFilename
  Module._resolveFilename = function (request, parent, ...rest) {
    for (const rule of rules) {
      const m = request.match(rule.re)
      if (!m) continue
      for (const t of rule.targets) {
        const mapped = t.replace(/<rootDir>/g, rootDir).replace(/\$(\d+)/g, (_, i) => m[Number(i)] || '')
        try { return prev.call(this, mapped, rootParent, ...rest) } catch {}
      }
      break // правило совпало, но цели не нашлись — пробуем обычное разрешение
    }
    return prev.call(this, request, parent, ...rest)
  }
}

function setupProject(tsDir, root, webpackConfig) {
  // пути от корня проекта: import 'app/store/...' + tsconfig/jsconfig paths + webpack resolve
  const { baseUrl, paths } = readPaths(root)
  const wp = readWebpack(root, webpackConfig)
  process.env.NODE_PATH = [baseUrl, ...wp.modules, path.join(root, 'node_modules')].join(path.delimiter)
  Module._initPaths()
  const aliases = Object.entries(paths).map(([from, to]) => ({
    prefix: from.replace(/\*$/, ''), wild: from.endsWith('*'), targets: [].concat(to).map((t) => path.resolve(baseUrl, t.replace(/\*$/, ''))),
  }))
  for (const [key, to] of Object.entries(wp.alias)) {
    const exact = key.endsWith('$')
    const name = exact ? key.slice(0, -1) : key
    const targets = [].concat(to).map((t) => path.resolve(root, t))
    aliases.push({ prefix: name, wild: false, targets })
    if (!exact) aliases.push({ prefix: name + '/', wild: true, targets })
  }
  const origResolve = Module._resolveFilename
  Module._resolveFilename = function (request, parent, ...rest) {
    for (const a of aliases) {
      if (a.wild ? request.startsWith(a.prefix) : request === a.prefix) {
        for (const t of a.targets) {
          try { return origResolve.call(this, a.wild ? path.join(t, request.slice(a.prefix.length)) : t, parent, ...rest) } catch {}
        }
      }
    }
    return origResolve.call(this, request, parent, ...rest)
  }

  for (const ext of ASSETS) Module._extensions[ext] = (m, f) => { m.exports = f.endsWith('.svg') ? path.basename(f) : {} }

  if (!tsDir) return
  let ts
  try { ts = require(path.join(tsDir, 'lib', 'typescript.js')) } catch { return }
  let hasReact = false
  try { require.resolve('react', { paths: [root] }); hasReact = true } catch {}
  const compile = (m, f) => {
    const out = ts.transpileModule(fs.readFileSync(f, 'utf8'), {
      fileName: f,
      compilerOptions: {
        module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, esModuleInterop: true,
        jsx: hasReact ? ts.JsxEmit.ReactJSX : ts.JsxEmit.React,
      },
    })
    m._compile(out.outputText, f)
  }
  const origJs = Module._extensions['.js']
  for (const ext of ['.ts', '.tsx', '.jsx', '.mts', '.cts']) Module._extensions[ext] = compile
  Module._extensions['.js'] = (m, f) => (f.includes(path.sep + 'node_modules' + path.sep) ? origJs(m, f) : compile(m, f))
}

process.on('message', ({ code, filename, tsDir, root, webpackConfig }) => {
  try { setupProject(tsDir, root || path.dirname(filename), webpackConfig) } catch (e) { reportError(e) }
  try { installModuleNameMapper(root || path.dirname(filename)) } catch (e) { send({ type: 'value', line: 1, text: `moduleNameMapper: ${e.message}`, kind: 'warn' }) }
  file = filename
  const dir = path.dirname(filename)
  const req = Module.createRequire(filename)
  const jest = makeJest(req)
  const globals = {
    jest, expect, test, it: test, describe, beforeEach: addHook('beforeEach'), afterEach: addHook('afterEach'),
    beforeAll: addHook('beforeAll'), afterAll: addHook('afterAll'),
  }
  Object.assign(global, globals) // как в Jest: доступно и в импортированных файлах
  const projectRoot = root || path.dirname(filename)
  try { runJestSetupFiles(projectRoot) } catch (e) { send({ type: 'value', line: 1, text: `setupFiles: ${e.message}`, kind: 'warn' }) }
  installVendorsShim(projectRoot)
  // import jest from 'jest' / import { jest } from '@jest/globals' → наш объект
  const fake = { ...jest, ...globals }
  for (const name of ['jest', '@jest/globals']) {
    try { require.cache[req.resolve(name)] = { exports: fake, loaded: true } } catch {}
  }
  const origResolveFake = Module._resolveFilename
  Module._resolveFilename = function (request, ...rest) {
    if (request === 'jest' || request === '@jest/globals') {
      try { return origResolveFake.call(this, request, ...rest) } catch {
        const key = '/__live_compile__/' + request
        require.cache[key] = { id: key, filename: key, exports: fake, loaded: true }
        return key
      }
    }
    return origResolveFake.call(this, request, ...rest)
  }
  // jest.mock поднимается: заранее помечаем модули, а подмена происходит при первом обращении к ним
  const mocked = new Set()
  for (const m of code.matchAll(/\bmock\(\s*(['"`])([^'"`]+)\1/g)) { try { mocked.add(req.resolve(m[2])) } catch {} }
  installMockLoader(mocked)
  const __q = (line, value) => {
    const show = (v) => send({ type: 'value', line, text: fmt([v]), kind: 'value', orig: true })
    if (value && typeof value.then === 'function') value.then(show, reportError)
    else show(value)
    return value
  }
  const __def = (m) => (m && m.__esModule && 'default' in m ? m.default : m)
  // JSX: если в проекте есть React — настоящий элемент, иначе простой объект для показа
  let React
  try { React = req('react') } catch { React = null }
  const __F = React ? React.Fragment : 'Fragment'
  const __h = (type, props, ...children) =>
    React ? React.createElement(type, props, ...children)
      : { type: typeof type === 'function' ? type.name || 'Component' : type, props: { ...props, children } }
  try {
    // обёртка на той же первой строке — номера строк не сдвигаются
    const fn = vm.runInThisContext(
      '(async function (require, module, exports, __filename, __dirname, __q, __def, test, it, describe, expect, __h, __F) {' + code + '\n})',
      { filename }
    )
    const mod = { exports: {} }
    fn(req, mod, mod.exports, filename, dir, __q, __def, test, test, describe, expect, __h, __F)
      .then(runTests, (e) => { reportError(e); return runTests() })
      .finally(() => send({ type: 'sync-done' }))
  } catch (e) {
    reportError(e) // SyntaxError
    send({ type: 'sync-done' })
  }
})
