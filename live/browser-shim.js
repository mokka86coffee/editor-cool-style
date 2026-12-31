// Loaded into the Live runner before anything else (node --require). Code written for the browser reaches for
// window, document, localStorage the moment it is imported; in plain Node that is "window is not defined" on the
// first import and nothing else runs. If the project has jsdom (most front-end projects do, for Jest), a real one is
// set up; otherwise light stand-ins that let the imports through.
// It also lets the process end by itself once the file is through (see the end of this file).
'use strict'
const path = require('path')
const Module = require('module')

function define(name, value) {
  try { Object.defineProperty(globalThis, name, { value, writable: true, configurable: true, enumerable: false }) } catch {}
}

function withJsdom() {
  let JSDOM
  try { JSDOM = Module.createRequire(path.join(process.cwd(), 'x.js'))('jsdom').JSDOM } catch { return false }
  if (!JSDOM) return false
  let dom
  try { dom = new JSDOM('<!doctype html><html><head></head><body><div id="root"></div><div id="app"></div></body></html>', { url: 'http://localhost/', pretendToBeVisual: true }) } catch { return false }
  const win = dom.window
  define('window', win); define('self', win); define('document', win.document); define('navigator', win.navigator)
  for (const k of Object.getOwnPropertyNames(win)) {
    if (k in globalThis || k.startsWith('_')) continue                       // Node's own timers, URL, fetch, console stay Node's
    try { Object.defineProperty(globalThis, k, { get: () => win[k], set: (v) => { define(k, v) }, configurable: true, enumerable: false }) } catch {}
  }
  if (!win.matchMedia) win.matchMedia = () => ({ matches: false, media: '', addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent() { return false } })
  for (const n of ['ResizeObserver', 'IntersectionObserver']) if (!win[n]) { const C = class { observe() {} unobserve() {} disconnect() {} takeRecords() { return [] } }; win[n] = C; if (!(n in globalThis)) define(n, C) }
  if (!globalThis.matchMedia) define('matchMedia', win.matchMedia)
  if (!win.scrollTo || /not implemented/i.test(String(win.scrollTo))) win.scrollTo = () => {}
  return true
}

function withStandIns() {
  const noop = () => {}
  const rect = () => ({ x: 0, y: 0, left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0, toJSON() { return {} } })
  const listeners = { addEventListener: noop, removeEventListener: noop, dispatchEvent: () => true }
  const makeEl = (tag) => {
    const el = {
      tagName: String(tag || 'div').toUpperCase(), nodeType: 1, style: {}, dataset: {}, children: [], childNodes: [], parentNode: null, parentElement: null,
      className: '', id: '', innerHTML: '', textContent: '', value: '', offsetWidth: 0, offsetHeight: 0, clientWidth: 0, clientHeight: 0, scrollTop: 0, scrollLeft: 0,
      classList: { add: noop, remove: noop, toggle: () => false, contains: () => false },
      setAttribute: noop, removeAttribute: noop, getAttribute: () => null, hasAttribute: () => false,
      appendChild: (c) => c, removeChild: (c) => c, insertBefore: (c) => c, replaceChild: (c) => c, append: noop, prepend: noop, remove: noop, cloneNode: () => makeEl(tag),
      querySelector: () => null, querySelectorAll: () => [], getElementsByTagName: () => [], getElementsByClassName: () => [], closest: () => null, matches: () => false, contains: () => false,
      getBoundingClientRect: rect, getClientRects: () => [], focus: noop, blur: noop, click: noop, scrollIntoView: noop, scrollTo: noop,
      getContext: () => new Proxy({}, { get: (t, k) => (k in t ? t[k] : noop), set: (t, k, v) => { t[k] = v; return true } }),
      ...listeners,
    }
    return el
  }
  const store = () => { const m = new Map(); return { getItem: (k) => (m.has(String(k)) ? m.get(String(k)) : null), setItem: (k, v) => { m.set(String(k), String(v)) }, removeItem: (k) => { m.delete(String(k)) }, clear: () => m.clear(), key: (i) => [...m.keys()][i] ?? null, get length() { return m.size } } }
  const body = makeEl('body'), head = makeEl('head'), html = makeEl('html')
  const document = {
    nodeType: 9, body, head, documentElement: html, readyState: 'complete', cookie: '', title: '', hidden: false, visibilityState: 'visible', activeElement: body, defaultView: null,
    createElement: makeEl, createElementNS: (ns, tag) => makeEl(tag), createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }), createDocumentFragment: () => makeEl('fragment'), createComment: () => ({ nodeType: 8 }),
    getElementById: () => null, querySelector: () => null, querySelectorAll: () => [], getElementsByTagName: () => [], getElementsByClassName: () => [], createEvent: () => ({ initEvent: noop }),
    ...listeners,
  }
  const win = globalThis
  document.defaultView = win
  define('window', win); define('self', win); define('document', document)
  if (!('navigator' in globalThis) || !globalThis.navigator || !globalThis.navigator.userAgent) define('navigator', { userAgent: 'node', platform: process.platform, language: 'en', languages: ['en'], onLine: true, clipboard: { writeText: async () => {}, readText: async () => '' } })
  const add = (name, value) => { if (!(name in globalThis)) define(name, value) }
  add('localStorage', store()); add('sessionStorage', store())
  add('location', { href: 'http://localhost/', origin: 'http://localhost', protocol: 'http:', host: 'localhost', hostname: 'localhost', port: '', pathname: '/', search: '', hash: '', assign: noop, replace: noop, reload: noop })
  add('history', { length: 1, state: null, pushState: noop, replaceState: noop, back: noop, forward: noop, go: noop })
  add('matchMedia', () => ({ matches: false, media: '', addListener: noop, removeListener: noop, ...listeners }))
  add('requestAnimationFrame', (cb) => setTimeout(() => cb(Date.now()), 16)); add('cancelAnimationFrame', (id) => clearTimeout(id))
  add('requestIdleCallback', (cb) => setTimeout(() => cb({ didTimeout: false, timeRemaining: () => 0 }), 1)); add('cancelIdleCallback', (id) => clearTimeout(id))
  add('getComputedStyle', () => new Proxy({}, { get: (t, k) => (k === 'getPropertyValue' ? () => '' : '') }))
  add('addEventListener', noop); add('removeEventListener', noop); add('dispatchEvent', () => true); add('scrollTo', noop); add('scroll', noop); add('alert', noop); add('confirm', () => false); add('open', () => null)
  add('innerWidth', 1280); add('innerHeight', 800); add('outerWidth', 1280); add('outerHeight', 800); add('devicePixelRatio', 1); add('scrollX', 0); add('scrollY', 0); add('pageXOffset', 0); add('pageYOffset', 0)
  add('screen', { width: 1280, height: 800, availWidth: 1280, availHeight: 800 })
  for (const n of ['ResizeObserver', 'IntersectionObserver', 'MutationObserver']) add(n, class { observe() {} unobserve() {} disconnect() {} takeRecords() { return [] } })
  for (const n of ['Node', 'Element', 'HTMLElement', 'SVGElement', 'HTMLInputElement', 'HTMLDivElement', 'HTMLCanvasElement', 'HTMLAnchorElement', 'HTMLImageElement', 'Document', 'DocumentFragment', 'Image', 'XMLHttpRequest', 'DOMParser', 'FileReader']) add(n, class {})
}

try { if (!withJsdom()) withStandIns() } catch { try { withStandIns() } catch {} }

// The channel to driver.js alone would keep the process alive for ever. runtime.js says 'sync-done' when the file and its tests are through:
// from then on only the file's own work (timers, connections) holds the process, and it ends when that is done.
if (process.send) {
  const send = process.send
  process.send = function (m, ...rest) {
    const r = send.call(process, m, ...rest)
    if (m && m.type === 'sync-done' && process.channel) process.channel.unref()
    return r
  }
}
