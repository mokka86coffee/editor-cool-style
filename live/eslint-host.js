'use strict';
// Beacon's ESLint host (F15, diag.go): one process per project, alive as long as the project is open.
// stdin: lines of JSON {id, file, text} (or {id, warm: true, file}: only make the ESLint of file's folder);
// stdout: lines of JSON {id, ok, items: [{line, col, endLine, endCol, sev: 1|2, msg, rule}], err?}.
// ESLint is the project's own (node_modules/eslint, looked for from the file up); one instance per folder that has it.
// A file that is ignored or has no config gives an empty list. Whatever else prints (a plugin's console.log) goes to stderr.
const path = require('path'), fs = require('fs'), readline = require('readline');

const out = process.stdout.write.bind(process.stdout);
const toErr = (...a) => { process.stderr.write(a.map(String).join(' ') + '\n'); };
console.log = console.info = console.warn = console.debug = toErr;
process.stdout.write = (chunk, ...rest) => process.stderr.write(chunk, ...rest);
const reply = obj => out(JSON.stringify(obj) + '\n');

const made = new Map();                                                // folder with node_modules/eslint → Promise of its ESLint
function eslintDir(file) {
  for (let dir = path.dirname(file); ;) {
    if (fs.existsSync(path.join(dir, 'node_modules', 'eslint', 'package.json'))) return dir;
    const up = path.dirname(dir); if (up === dir) return ''; dir = up;
  }
}
async function make(dir) {
  let mod;
  try { mod = require(require.resolve('eslint', { paths: [dir] })); } catch (e) { mod = require(path.join(dir, 'node_modules', 'eslint')); }
  let ESLint = mod.ESLint;
  if (typeof mod.loadESLint === 'function') { try { ESLint = await mod.loadESLint({ cwd: dir }); } catch (e) { } }   // flat config or eslintrc, as the project has it
  if (typeof ESLint !== 'function') throw new Error('eslint: no ESLint class');
  return new ESLint({ cwd: dir });
}
function eslintOf(dir) {
  let p = made.get(dir);
  if (!p) { p = make(dir); made.set(dir, p); p.catch(() => made.delete(dir)); }
  return p;
}
const noConfig = e => /config(uration)? (file )?(was )?(not )?found|could not find config|no eslint configuration/i.test(String(e && e.message || e));

async function lint(file, text) {
  const dir = eslintDir(file); if (!dir) return [];
  const es = await eslintOf(dir);
  try {
    if (typeof es.isPathIgnored === 'function' && await es.isPathIgnored(file)) return [];
    const res = await es.lintText(text, { filePath: file, warnIgnored: false });
    const items = [];
    for (const r of res || []) for (const m of r.messages || []) {
      if (!m.ruleId && /^File ignored/.test(m.message || '')) continue;
      items.push({ line: m.line || 1, col: m.column || 1, endLine: m.endLine || m.line || 1, endCol: m.endColumn || m.column || 1, sev: m.severity === 2 ? 2 : 1, msg: m.message || '', rule: m.ruleId || '' });
    }
    return items;
  } catch (e) { if (noConfig(e)) return []; throw e; }
}

async function handle(q) {
  try {
    if (q.warm) {
      const dir = eslintDir(q.file);
      if (dir) { try { await lint(path.join(dir, '__beacon_warm__.js'), ''); } catch (e) { } }   // loads the config and its plugins
      return reply({ id: q.id, ok: true, items: [] });
    }
    reply({ id: q.id, ok: true, items: await lint(q.file, q.text || '') });
  } catch (e) { reply({ id: q.id, ok: false, items: [], err: String(e && e.message || e).split('\n')[0] }); }
}

readline.createInterface({ input: process.stdin }).on('line', l => { let q; try { q = JSON.parse(l); } catch (e) { return; } handle(q); }).on('close', () => process.exit(0));
