'use strict';
// ---- start-up: the first paint of every part, then the socket (or the draft when opened as a file) ----
lsSet('beacon-syn', synI); synPut(); setSize(szI, true);
if (document.fonts) document.fonts.addEventListener('loadingdone', relayout);
lsSet('beacon-font', fi); fontPut(); relayout();
if (location.hash === '#debug') window.__bx = { call, state: () => ({ nLines, states: states.join(''), unit: cur && cur.unit, fileList, rows: palHits.map(r => r.t + ':' + (r.name || r.path || r.text)), sel: palSel, mode: palMode }) };   // test hook
if (demo) show(addDoc('черновик.ts', `// сервер не запущен: это черновик, он никуда не сохраняется
const beacon = {
    name: 'Vela Sahar',
    radius: 120,
    active: true,
};

export const find = (noise: string) =>
    \`\${beacon.name}: сигнал в \${noise}\`;`, 0, false));
else { show(null); connect(); }
let vis = true, rt = 0, lw = 0, lh = 0;
new IntersectionObserver(e => { const v = e[0].isIntersecting; vis = v; kick(); }).observe(hero);   // no work while the hero is off screen
function heroBuild() { lw = hero.clientWidth; lh = hero.clientHeight; build(); kick(); }       // the scene for the present size: at the start and after a resize, nowhere else; build() reads the place of the coins for the fan
addEventListener('resize', () => { if (hero.clientWidth === lw && Math.abs(hero.clientHeight - lh) < 120) return; clearTimeout(rt); rt = setTimeout(heroBuild, 180); });
heroBuild();
