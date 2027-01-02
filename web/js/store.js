'use strict';
// ---- settings kept in the browser (localStorage); those of PREFS are one set for the machine ----
const lsGet = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } };
function lsSet(k, v) {
  const s = JSON.stringify(v);
  try { if (localStorage.getItem(k) === s) return; localStorage.setItem(k, s); } catch (e) { return; }
  if (pf.loaded && PREFS.includes(k)) { pf.dirty.add(k); prefKeep(); prefFlush(); }
}
// The set lives in ~/.beacon/prefs.json (prefs.go), over SSH behind POST /prefs (keptCall in tasks.js); localStorage is its copy at this address,
// which the modules read while they load. net.js enter asks for the file once per load of the page (prefSync). No file: this address sends its whole
// set. The file differs from what the page started with: the file goes to localStorage and the page is loaded again, once and never over an open
// file. After that a change reads the file, puts its own key in and saves. An error or a file that cannot be read: nothing is written on either side.
const PREFS = ['coins', 'wx', 'pomo', 'theme', 'font', 'syn', 'size', 'snd', 'fmt', 'fx', 'fx-idle', 'map', 'hlfn', 'pocket', 'edh', 'sideseen', 'find', 'tree', 'kmth', 'kfont', 'ksyn'].map(k => 'beacon-' + k);
function prefHere() { const o = {}; try { for (const k of PREFS) { const v = localStorage.getItem(k); if (v !== null) o[k] = v; } } catch (e) {} return o; }
// at: the set the page started with; loaded: the file has answered; dirty: keys the file has not taken yet; saving: a save is on its way; again: this load is the second one
const pf = { at: prefHere(), loaded: false, dirty: new Set(), saving: false, again: false };
try { pf.again = !!sessionStorage.getItem('beacon-prefs-again'); sessionStorage.removeItem('beacon-prefs-again'); pf.dirty = new Set(JSON.parse(sessionStorage.getItem('beacon-prefs-dirty') || '[]')); } catch (e) {}
function prefKeep() { try { sessionStorage.setItem('beacon-prefs-dirty', JSON.stringify([...pf.dirty])); } catch (e) {} }   // a reload before the save has gone does not lose the change
function prefSync() { if (pf.loaded) prefFlush(); else prefLoad(); }
function prefLoad() {
  keptCall('/prefs', 'prefs').then(r => {
    const far = r.has ? r.items[0] : {}; if (pf.loaded || !far) return;
    const over = k => k === 'beacon-pomo' && pomoOver(far[k]), other = PREFS.filter(k => !over(k) && typeof far[k] === 'string' && far[k] !== pf.at[k] && !pf.dirty.has(k));
    for (const k of other) localStorage.setItem(k, far[k]);
    if (other.length && !pf.again && !order.length) { sessionStorage.setItem('beacon-prefs-again', '1'); location.reload(); return; }
    pf.loaded = true;
    const here = prefHere(); for (const k in here) if (here[k] !== far[k] && !over(k)) pf.dirty.add(k);   // what the file has not, and what changed while the page was loading
    prefFlush();
  }).catch(() => {});                                                                          // stays as it is: the next connection asks again
}
// one save at a time; a key leaves dirty when the file has its value; a failed save goes again with the next change or connection
async function prefFlush() {
  if (pf.saving || !pf.dirty.size) return;
  let ok = false; pf.saving = true;
  try {
    const r = await keptCall('/prefs', 'prefs'), here = prefHere(), set = r.has ? r.items[0] : here;
    if (!set) throw new Error('prefs unreadable');
    for (const k of pf.dirty) if (k in here) set[k] = here[k];
    await keptCall('/prefs', 'prefssave', { items: [set] }); ok = true;
    const now = prefHere(); for (const k of pf.dirty) if (now[k] === set[k] || !(k in now)) pf.dirty.delete(k);
    prefKeep();
  } catch (e) {}
  pf.saving = false; if (ok) prefFlush();
}
