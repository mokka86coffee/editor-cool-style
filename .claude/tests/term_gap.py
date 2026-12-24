# Р76: a flood (over 100 new rows in a frame) does not touch the rows already printed; the rows between come in portions. ORIG=<file>: another term-view.js
import os, sys
sys.path.insert(0, os.environ.get('TESTS') or os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
HELP = r"""
window.frames = async (n = 3) => { for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame); };
window.mk = async (c = 60, r = 12, o = {}) => { if (window.v) v.stop(); tmLog.textContent = ''; window.v = termView(tmLog, termScreen(c, r, { limit: 1500 }), o); v.fx(!!o.effects); await frames(); };
window.gapSeq = (n, t = 'x') => { let s = ''; for (let i = 0; i < n; i++) s += t + ' ' + i + '\r\n'; v.feed(s); };
window.gapLines = () => [...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent.replace(/\s/g, ''));
// the lines as the model has them: the last ones, as many as the page holds
window.gapWant = () => { const l = []; for (const r of v.m.hist.concat(v.m.rows)) { const t = v.m.text(r).replace(/\s/g, ''); if (r.cont && l.length) l[l.length - 1] += t; else l.push(t); } while (l.length && !l[l.length - 1].trim()) l.pop(); return l.map(t => t.trimEnd()); };
window.gapSame = () => { const a = gapLines(), b = gapWant(); while (a.length && !a[a.length - 1]) a.pop(); if (!a.length) return b.length ? 'empty' : ''; const c = b.slice(-a.length); for (let i = 1; i < a.length; i++) if (a[i] !== c[i]) return i + ' of ' + a.length + ': ' + a[i].slice(0, 40) + ' | ' + (c[i] || '').slice(0, 40); return document.querySelectorAll('#tmLog .v-r').length >= Math.min(1480, v.m.hist.length) ? '' : 'short ' + a.length; };
"""
s = start(build(), project(), cwd=REPO)
with browser() as br:
    pg = page(br, s.url); ready(pg); pg.add_script_tag(content=HELP); j = pg.evaluate
    if os.environ.get('ORIG'): pg.add_script_tag(content=open(os.environ['ORIG'], encoding='utf-8').read())
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
    j('tmLive(false)')
    r = j("""(async () => { await mk(); gapSeq(200, 'old'); await frames(12); const old = [...document.querySelectorAll('#tmLog .tl')], set = new Set(old); let touched = 0, all = 0;
      const o = new MutationObserver(l => { for (const x of l) { all++; if (x.type === 'childList') { if (set.has(x.target)) touched++; for (const n of [...x.removedNodes, ...x.addedNodes]) if (set.has(n)) touched++; } } }); o.observe(tmLog, { childList: true, subtree: true, attributes: true });
      gapSeq(200, 'new'); await frames(12); o.disconnect(); return { touched, all, stay: old.filter(e => e.isConnected).length, n: old.length, same: gapSame() }; })()""")
    check('200 rows after 200: the old lines are not touched', r['touched'] <= 2 and r['stay'] >= r['n'] - 1 and r['same'] == '', r)
    # the rows of the old screen written over in the same frame as the flood count too: 100 rows and the screen (12) at most
    r = j("""(async () => { await mk(); gapSeq(50, 'old'); await frames(6); let max = 0; const no = [];
      const o = new MutationObserver(l => { const s = new Set(); for (const x of l) { if (x.target.classList && x.target.classList.contains('v-r')) s.add(x.target); for (const a of x.addedNodes) if (a.nodeType === 1) { if (a.classList.contains('v-r')) s.add(a); else for (const b of a.querySelectorAll('.v-r')) s.add(b); } } no.push(s.size); max = Math.max(max, s.size); }); o.observe(tmLog, { childList: true, subtree: true });
      let s = '\\x1b[H'; for (let i = 0; i < 12; i++) s += 'поверх ' + i + '\\x1b[K\\r\\n'; v.feed(s); gapSeq(400, 'new'); await frames(20); o.disconnect(); return { max, no, same: gapSame() }; })()""")
    check('a flood over a screen written anew: at most 100 rows and the screen in a frame', r['max'] <= 112 and r['same'] == '', r)
    r = j("""(async () => { const bad = []; let gaps = 0, seed = 7; const rnd = n => (seed = (seed * 1103515245 + 12345) % 2147483648) % n, b = document.getElementById('term');
      for (let run = 0; run < 6; run++) { await mk(30, 12);
        for (let i = 0; i < 40; i++) { const k = rnd(12);
          if (k < 4) gapSeq(101 + rnd(260), 'f' + i); else if (k < 5) gapSeq(101 + rnd(150), 'длинная строка с переносом по ширине панели ' + i); else if (k < 7) gapSeq(1 + rnd(60), 's' + i); else if (k === 7) { b.scrollTop = rnd(b.scrollHeight); await frames(1 + rnd(3)); }
          else if (k === 8) v.feed('\\x1b[?1049hfull'); else if (k === 9) v.feed('\\x1b[?1049l'); else if (k === 10) { if (!rnd(4)) v.clear(); else v.feed('\\x1b[3J'); } else v.resize(20 + rnd(30), 12);
          await frames(rnd(4)); }
        v.feed('\\x1b[?1049l'); v.bottom(); await frames(3); v.bottom(); await frames(45); const e = gapSame(); if (e) bad.push([run, e]); }
      return bad; })()""")
    check('240 random steps with floods: the page is the model, line by line', r == [], r)
    r = j("""(async () => { await mk(20, 12, { effects: true }); gapSeq(130, 'old'); await frames(10); v.feed('хвост длиннее двадцати знаков, без конца'); await frames(3); v.feed(' и ещё\\r\\n'); let s = ''; for (let i = 0; i < 700; i++) s += 'длинная строка номер ' + i + '\\r\\n'; v.feed(s);
      let n = 0; while (!gapLines().some(t => t.endsWith('номер699')) && n++ < 60) await frames(1); const mid = gapLines().length;
      document.activeElement.blur(); const rows = [...document.querySelectorAll('#tmLog .v-r')], g = getSelection(), q = document.createRange(); q.setStart(rows[0], 0); q.setEnd(rows[rows.length - 1], rows[rows.length - 1].childNodes.length); g.removeAllRanges(); g.addRange(q); await new Promise(r => setTimeout(r, 60));
      const got = v.copied().split('\\n').map(t => t.replace(/\\s/g, '')), w = gapWant(); const froze = gapLines().length; g.removeAllRanges(); await frames(40); return { mid, froze, all: w.length, copy: got.length, eq: got.every((t, i) => t === w[w.length - got.length + i]), first: got[0], end: gapSame(), flash: document.querySelectorAll('#tmLog .tl.new').length }; })()""")
    check('selected while the middle is not drawn yet: the copy has it; then it is drawn, no flashes', r['eq'] and r['end'] == '' and r['flash'] == 0, r)
    print('     ', r)
    r = j("""(async () => { await mk(); gapSeq(300, 'old'); await frames(10); gapSeq(900, 'new'); const b = document.getElementById('term'); await frames(2); b.scrollTop = 40; await frames(30); const e = gapSame(); return { e, top: b.scrollTop, h: b.scrollHeight }; })()""")
    check('gone up while the middle comes: it is drawn whole, the reader stays up', r['e'] == '' and r['top'] < 200, r)
    check('no errors on the page', pg.errs == [], pg.errs)
done('term_gap')
stop(s)
