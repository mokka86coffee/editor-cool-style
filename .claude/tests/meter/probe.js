// The counters of .claude/tests/meter/scenarios.py: put into the page before its own scripts (an init script of Playwright).
// Counts what the page does, by the place in the page's code that asked for it (file:line from the stack):
//   wsOut / wsIn  messages of every WebSocket, by command (op) and by event (ev/k), and their bytes
//   timer         calls of setTimeout / setInterval callbacks, by the place that set the timer and its delay
//   raf           calls of requestAnimationFrame callbacks, by the place that asked for the frame
//   ev            calls of event listeners, by event type and the place that added the listener
//   obs           calls of Mutation/Resize/IntersectionObserver callbacks, by the place that made the observer
//   mut           changes of the DOM (a MutationObserver of the probe over the whole document), by the nearest element with an id
//   fn            calls of the page's global functions (function declarations), after __m.wrapAll(); a function handed to a listener
//                 or a timer before wrapAll() is called directly and is seen in ev / timer, not here
//   fnT           with __m.time = true: milliseconds inside each of those functions, the functions it calls included (a hint, not a result)
// __m.bare = [names] before wrapAll(): these are left unwrapped. For a function called tens of thousands of times in one pass (railWord: once per
// character of the parse) when times are read: the wrapper costs more than the function, and the caller's fnT shows the wrapper, not the code.
// __m.take() gives the counters and starts them from zero. Nothing of the page is changed but the identity of the wrapped functions.
(() => {
  if (window.__m) return;
  const Z = () => ({ wsOut: {}, wsOutB: 0, wsIn: {}, wsInB: 0, timer: {}, raf: {}, ev: {}, fn: {}, fnT: {}, mut: {}, obs: {}, fetch: {} });
  let C = Z(); const M = window.__m = { on: true, wrapped: 0, listeners: {} };
  const bump = (o, k, n) => { o[k] = (o[k] || 0) + (n || 1); };
  // the page is one document with its scripts inlined under their names (js/…, one line lower than in the file); a file read by src has its address
  const site = () => { const s = (new Error().stack || '').split('\n'); for (let i = 2; i < s.length; i++) { const m = /((?:js|live)\/[\w\/.-]+\.js)[^\s:)]*:(\d+):\d+/.exec(s[i]); if (m) return m[1].replace(/^js\//, '') + ':' + (m[2] - (/https?:/.test(s[i]) ? 0 : 1)); } return '?'; };
  const base = new Set(Object.getOwnPropertyNames(window));
  const canon = new WeakMap(), wraps = new WeakMap();                                          // canon: the counting wrapper of a global function -> the function itself
  for (const name of ['setTimeout', 'setInterval']) { const real = window[name];
    window[name] = function (f, ms, ...a) { if (typeof f !== 'function') return real.call(window, f, ms, ...a); const k = name + ' ' + site() + ' ' + (ms | 0) + 'ms';
      return real.call(window, function () { if (M.on) bump(C.timer, k); return f.apply(this, arguments); }, ms, ...a); }; }
  const raf = window.requestAnimationFrame;
  window.requestAnimationFrame = function (f) { const k = site(); return raf.call(window, function (t) { if (M.on) bump(C.raf, k); return f(t); }); };
  const add = EventTarget.prototype.addEventListener, rem = EventTarget.prototype.removeEventListener;
  EventTarget.prototype.addEventListener = function (type, f, o) {
    if (typeof f !== 'function') return add.call(this, type, f, o);
    const key = canon.get(f) || f; let w = wraps.get(key);
    if (!w) { const k = site(); w = function (e) { if (M.on) bump(C.ev, ((e && e.type) || type) + ' ' + k); return f.apply(this, arguments); }; wraps.set(key, w); }
    bump(M.listeners, type); return add.call(this, type, w, o); };
  EventTarget.prototype.removeEventListener = function (type, f, o) { const w = typeof f === 'function' && wraps.get(canon.get(f) || f); if (w) bump(M.listeners, type, -1); return rem.call(this, type, w || f, o); };
  const WS = window.WebSocket;
  window.WebSocket = class extends WS {
    constructor(...a) { super(...a); add.call(this, 'message', m => { if (!M.on) return; let k = 'bin'; const d = m.data;
      if (typeof d === 'string') { try { const o = JSON.parse(d); k = o.ev ? 'ev:' + o.ev + (o.k ? '/' + o.k : '') : 'reply'; } catch (e) { k = 'text'; } }
      bump(C.wsIn, k); C.wsInB += d.length || d.byteLength || d.size || 0; }); }
    send(d) { if (M.on) { let k = 'bin'; if (typeof d === 'string') { try { k = JSON.parse(d).op || '?'; } catch (e) { k = 'text'; } } bump(C.wsOut, k); C.wsOutB += d.length || d.byteLength || d.size || 0; } return super.send(d); } };
  const MO = window.MutationObserver;
  for (const name of ['MutationObserver', 'ResizeObserver', 'IntersectionObserver']) { const R = window[name]; if (!R) continue;
    window[name] = class extends R { constructor(f, o) { const k = name + ' ' + site(); super(function () { if (M.on) bump(C.obs, k); return f.apply(this, arguments); }, o); } }; }
  new MO(rs => { if (!M.on) return; for (const r of rs) { let e = r.target.nodeType === 1 ? r.target : r.target.parentElement; while (e && !e.id) e = e.parentElement; bump(C.mut, (e ? '#' + e.id : '<html>') + ' ' + r.type); } })
    .observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  const ft = window.fetch; if (ft) window.fetch = function (u) { if (M.on) { try { bump(C.fetch, new URL(typeof u === 'string' ? u : u.url, location.href).pathname); } catch (e) { bump(C.fetch, '?'); } } return ft.apply(this, arguments); };
  M.wrapAll = () => { let n = 0;
    for (const name of Object.getOwnPropertyNames(window)) { if (base.has(name) || name.startsWith('__') || (M.bare && M.bare.includes(name))) continue;
      let f; try { f = window[name]; } catch (e) { continue; }
      if (typeof f !== 'function' || canon.has(f) || /^class\s/.test(Function.prototype.toString.call(f))) continue;
      const w = function () { if (M.on) bump(C.fn, name);
        if (!M.time || !M.on) return new.target ? Reflect.construct(f, arguments, new.target) : f.apply(this, arguments);
        const t = performance.now(); try { return new.target ? Reflect.construct(f, arguments, new.target) : f.apply(this, arguments); } finally { C.fnT[name] = (C.fnT[name] || 0) + performance.now() - t; } };
      try { Object.assign(w, f); w.prototype = f.prototype; window[name] = w; if (window[name] === w) { canon.set(w, f); n++; } } catch (e) {} }
    return M.wrapped += n; };
  M.take = () => { const c = C; C = Z(); return c; };
})();
