# F19 черновик: кнопка «в карман» в окне определения (база main 03b4b62)
Задача владельца: кнопка в окне Cmd+клик превращает показанное определение в карточку кармана, как Alt+A; без новых горячих клавиш, без настроек/таймеров.
Состояние: код был написан и проходил свой сценарий (f19.py 17/17 вместе с D122), потом по указанию снят из рабочей копии ДО прихода просьбы о черновике; патча не осталось. Ниже — всё, чтобы восстановить за ~5 правок.
1. web/js/tools/pocket.js:62 pocketPut — хвост (размер, push, flash) вынести в общую
   `pocketAdd(code, path, line, at, once)`: pocketWait; проверка POCKET_CODE; если once и есть карточка с тем же path+line+code+root —
   `pocket.fresh = same; pocketPaint(); flash('уже в кармане')` (повтор анимации .in); иначе c = {...}, при at — `c.pos = [x/innerWidth*1e4, y/innerHeight*1e4]`;
   вытеснение старейшей незакреплённой; push; pocket.fresh = c; pocketSet; flash. pocketPut зовёт `pocketAdd(code, cur.path, line)` (Alt+A дубли по-прежнему разрешает).
2. web/index.html:70 в .pk-bar #df после #dfCount: `<button type="button" id="dfPk" class="cap" tabindex="-1" title="Сделать карточкой кармана"><svg viewBox="0 0 12 12">скрепка</svg>в карман</button>`.
3. web/js/tools/def.js dfPaint: `$('dfPk').hidden = !b;`; функция dfPocket: b = df.defs[df.i]; raw = b.lines.join('\n'); code = pocketCut(raw);
   line = b.from + (число пустых строк в начале raw); r = $('df').getBoundingClientRect(); `if (pocketAdd(code, b.path, line, [r.left, r.top], true)) dfClose(true)`;
   на #dfPk mousedown → preventDefault (окно не теряет клавиатуру), click → dfPocket.
4. web/css/tools/peek.css: #dfPk тихий (#50687a, cap, рамка-слева 1px), :hover → var(--hot) + свечение; svg 11px stroke currentColor.
   ВАЖНО: #df, #rv z-index 8 → 26 (над #pocket 25, под #ses 30): иначе карточка, вставшая на место окна, перекрывает кнопку при следующем открытии.
5. Сценарий .claude/tests/f19.py (переписать): app.ts с функцией compute на 16 строк + вызов; F12 → кнопка видна → клик: окно закрыто, +1 карточка,
   путь app.ts, строка 3, код = тело; карточка на месте окна (±3px); перезагрузка — на месте; повтор — нет второй, у неё класс .in; Alt+клик убирает;
   Alt+A по строке; Esc/Enter в окне как раньше; консоль чистая. Снимки: F19_SHOT, тема «лёд» + Martian Mono через setTheme/setFont.
Не сделано: README.md, HOTKEYS.md, CONTEXT.md; Cmd+клик мышью не проверен (окно открывалось F12); прогоны f9/session_keys/smoke с кнопкой не делались.
К D122 (шрифты) относятся только view.js, pocket.css, peek.css (#dfCode,#rvCode) и проверки в f9/def_page — они уже в d122.patch.
