// frame meter: off unless the address ends with #fps or localStorage['beacon-fps'] = '1'; then a small line in the corner, once a second:
// frames per second, the 95th percentile of the frame interval, the share of frames longer than 20 ms and glScale (all over the last 5 s).
// It reads the scene loop's own state (running, glScale in stage.js) and changes nothing in it. Off, it does nothing past this one check.
(() => {
  let on = location.hash === '#fps';
  try { on = on || localStorage.getItem('beacon-fps') === '1'; } catch (e) {}
  if (!on) return;
  const el = document.createElement('div'), txt = document.createTextNode('');
  el.id = 'fpsMeter'; el.setAttribute('aria-hidden', 'true'); el.appendChild(txt);
  el.style.cssText = 'position:fixed;left:8px;bottom:6px;z-index:2147483000;width:46ch;height:16px;contain:strict;pointer-events:none;'
    + 'font:11px/16px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:rgba(200,214,226,.55);white-space:pre;overflow:hidden';
  document.body.appendChild(el);
  const KEEP = 5000, ts = [];                     // frame times of the last 5 s
  let last = 0;
  const tick = ms => {
    if (last) ts.push(ms);
    last = ms;
    while (ts.length && ms - ts[0] > KEEP) ts.shift();
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  const sceneOn = () => typeof running === 'boolean' && running;
  const scale = () => (typeof glScale === 'number' ? +glScale.toFixed(2) : '—');
  setInterval(() => {
    if (!sceneOn()) { ts.length = 0; last = 0; txt.data = `сцена спит · glScale ${scale()}`; return; }
    const d = [];
    for (let i = 1; i < ts.length; i++) d.push(ts[i] - ts[i - 1]);
    if (!d.length) { txt.data = `— к/с · glScale ${scale()}`; return; }
    const sum = d.reduce((a, b) => a + b, 0), fps = d.length * 1000 / sum;
    const s = d.slice().sort((a, b) => a - b), p95 = s[Math.min(s.length - 1, Math.floor(s.length * .95))];
    const long = d.filter(x => x > 20).length * 100 / d.length;
    txt.data = `${fps.toFixed(0)} к/с · p95 ${p95.toFixed(1)} мс · >20 мс ${long.toFixed(0)}% · glScale ${scale()}`;
  }, 1000);
})();
