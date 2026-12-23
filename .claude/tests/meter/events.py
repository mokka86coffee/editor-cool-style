# Does the update COME where the person waits for it, now that the page is told by the event "repo" and asks nothing itself (Р54-Р56)?
# Not a pass/fail test: for each case - which sign on the page changed, in how many seconds, and what went over the socket meanwhile.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/events.py [--only в]
# Signs: label = the text of #gitBranch (the screen); radar = rd.chg (what the radar paints from); marks = the count of marked lines of the
# current tab (cur.marks, what draw() paints from); text = ta.value; palette = fileList; the commit window = the rows of #cmFiles (the screen).
# Later than LATE seconds or never = a defect. The times are of a loaded machine: a hint, but the 5 s limit is what the person feels.
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
LATE = 5; LIMIT = 9
import beacon_test; beacon_test.HL_OFF = False
from beacon_test import *

os.environ.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  return "x{i}" + b;\n}}\n\n' for i in range(n))
FILES = {'a.ts': src(20), 'b.ts': src(10), 'c.ts': 'export const c = 1;\n', 'README.md': '# demo\n'}
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
binary = build(); proj = project(FILES, git=True)
def git(*a, check=True): return subprocess.run(['git', *a], cwd=proj, check=check, capture_output=True, text=True).stdout
bare = os.path.join(TMP, 'remote.git'); subprocess.run(['git', 'init', '-q', '--bare', bare], check=True)
git('remote', 'add', 'origin', bare); git('push', '-q', '-u', 'origin', 'HEAD'); MAIN = git('rev-parse', '--abbrev-ref', 'HEAD').strip()
def outside(name, text, mode='a'):
    with open(os.path.join(proj, name), mode) as f: f.write(text)
srv = start(binary, proj, cwd=REPO)
rows = []   # (case, sign, seconds or None, how)

SIGNS = """() => { const g = id => document.getElementById(id), d = n => docs.get(n);
  return { label: g('gitBranch').textContent, radar: rd.chg.map(c => c.path + ':' + c.st).sort().join(','),
    marks: cur && cur.marks ? Array.from(cur.marks).filter(x => x).length : -1, cur: cur ? cur.path : '', text: ta.value,
    files: fileList.join(','), cm: g('cm').hidden ? null : [...g('cmFiles').querySelectorAll('input')].map(b => (b.closest('label') || b.parentNode).textContent.trim().slice(0, 30) + (b.checked ? ' [x]' : ' [ ]')).join(' | '),
    cmHead: g('cm').hidden ? '' : g('cm').innerText.slice(0, 160).replace(/\\n+/g, ' / '),
    other: Object.fromEntries([...docs.keys()].map(k => [k, { stale: !!d(k).headStale, text: d(k) === cur ? ta.value : d(k).text, dirty: !!d(k).dirty }])) }; }"""

with browser() as br:
    pg = page(br, srv.url, init=PROBE)
    def signs(): return pg.evaluate(SIGNS)
    def took():
        tot = {'wsOut': {}, 'wsIn': {}}
        for f in pg.frames:
            try: c = f.evaluate("window.__m ? __m.take() : null")
            except Exception: c = None
            for k in tot:
                for n, v in ((c or {}).get(k) or {}).items(): tot[k][n] = tot[k].get(n, 0) + v
        return ' '.join(f'{a}×{b}' for a, b in sorted(tot['wsOut'].items())) or '—', ' '.join(f'{a}×{b}' for a, b in sorted(tot['wsIn'].items())) or '—'
    def watch(case, t0, conds, limit=LIMIT, how=''):
        """conds: {sign: test(signs) -> bool}; all polled together from t0; prints the time of each, the socket's traffic since the last watch"""
        left = dict(conds); got = {}; s = {}
        while left and time.time() - t0 < limit:
            try: s = signs()
            except Exception: s = {}
            for k in list(left):
                try:
                    if s and left[k](s): got[k] = time.time() - t0; del left[k]
                except Exception: pass
            time.sleep(.04)
        out, inn = took()
        for k in conds:
            sec = got.get(k); verdict = 'НЕТ' if sec is None else ('да, ПОЗДНО' if sec > LATE else 'да')
            print(f"  {case} · {k}: {verdict}" + (f" за {sec:.2f} с" if sec is not None else f" за {limit} с") + (f"  [{how}]" if how else '')); rows.append((case, k, sec, how))
        print(f"      сокет →: {out}   ←: {inn}   сейчас: метка «{s.get('label')}», радар «{s.get('radar')}», пометок {s.get('marks')}, вкладка {s.get('cur')}"); sys.stdout.flush()
        return not left
    def case(name, fn):
        if ONLY and ONLY not in name.split()[0]: return
        print(f'\n== {name}'); sys.stdout.flush()
        try: took(); fn()
        except BaseException as e: print(f'  !! {name}: {str(e)[:300]}'); rows.append((name, 'сценарий не дошёл до конца', None, str(e)[:120]))
    def hidden(on):
        pg.evaluate("on => { if (on) { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); } else { delete document.hidden; delete document.visibilityState; } document.dispatchEvent(new Event('visibilitychange')); }", on)
    def w_event(n): pg.evaluate("n => window.dispatchEvent(new Event(n))", n)
    def tab(i): pg.focus('#ta'); pg.keyboard.press(f'Alt+{i}'); time.sleep(.3)
    def edit(ch='z'): pg.evaluate("() => { ta.focus(); ta.setSelectionRange(0, 0); }"); pg.keyboard.type(ch); time.sleep(.4)
    def term(cmd): t0 = time.time(); term_run(pg, cmd); return t0
    def quiet(sec=1.5): time.sleep(sec); took()

    ready(pg); time.sleep(1); open_file(pg, 'a.ts'); open_file(pg, 'b.ts'); tab(1); time.sleep(1)
    pg.keyboard.press('Alt+t'); term_ready(pg); time.sleep(1)
    s = signs(); print('начало:', {k: s[k] for k in ('label', 'radar', 'marks', 'cur')}, ' ветка', MAIN, ' режим терминала:', pg.evaluate("tm.zle ? 'zle' : 'другой'"))

    def c_save():
        edit(); took(); t0 = time.time(); pg.keyboard.press('Meta+s')
        watch('в', t0, {'радар: a.ts': lambda s: 'a.ts:M' in s['radar'], 'метка: !': lambda s: '!' in s['label'], 'пометки строк (есть с набора)': lambda s: s['marks'] > 0}, how='Cmd+S')
        tab(2); edit(); pg.keyboard.press('Meta+s'); time.sleep(1.5); tab(1); time.sleep(.5)
    case('в сохранение файла', c_save)

    def c_commit():
        quiet(); t0 = term('git commit -qam c1')
        watch('а', t0, {'метка: без !, ⇡1': lambda s: '!' not in s['label'] and '⇡1' in s['label'], 'радар пуст': lambda s: s['radar'] == '', 'пометки текущей вкладки сняты': lambda s: s['marks'] == 0,
                        'другая вкладка помечена «перечитать»': lambda s: s['other']['b.ts']['stale']}, how='git commit -qam в терминале')
        t0 = time.time(); tab(2); watch('а', t0, {'пометки вкладки, на которую переключились': lambda s: s['cur'] == 'b.ts' and s['marks'] == 0}, how='Alt+2 после коммита'); tab(1)
    case('а git commit в терминале', c_commit)

    def c_branch():
        quiet(); t0 = term('git checkout -q -b x'); watch('б', t0, {'метка: x': lambda s: s['label'].startswith('x')}, how='git checkout -b x в терминале')
        quiet(); t0 = term('git checkout -q ' + MAIN); watch('б', t0, {'метка: обратно ' + MAIN: lambda s: s['label'].startswith(MAIN)}, how='git checkout в терминале')
    case('б git checkout -b в терминале', c_branch)

    def c_outside_edit():
        quiet(); t0 = time.time(); outside('a.ts', '// EXT_A\n')
        watch('г', t0, {'текст текущей вкладки': lambda s: 'EXT_A' in s['text'], 'пометки': lambda s: s['marks'] > 0, 'радар: a.ts': lambda s: 'a.ts:M' in s['radar'], 'метка: !': lambda s: '!' in s['label']}, how='запись в a.ts извне')
        quiet(); t0 = time.time(); outside('b.ts', '// EXT_B\n')
        watch('г', t0, {'текст вкладки не на экране': lambda s: 'EXT_B' in (s['other']['b.ts']['text'] or ''), 'радар: b.ts': lambda s: 'b.ts:M' in s['radar']}, how='запись в b.ts (вкладка открыта, не на экране)')
        t0 = time.time(); tab(2); watch('г', t0, {'текст и пометки после переключения': lambda s: s['cur'] == 'b.ts' and 'EXT_B' in s['text'] and s['marks'] > 0}, how='Alt+2'); tab(1)
    case('г чужая правка открытого файла', c_outside_edit)

    def c_outside_new():
        quiet(); t0 = time.time(); outside('new1.txt', 'new\n', 'w')
        watch('д', t0, {'радар: new1.txt': lambda s: 'new1.txt:A' in s['radar'], 'метка: ?': lambda s: '?' in s['label'], 'палитра (список файлов, не открывая)': lambda s: 'new1.txt' in s['files']}, how='новый файл извне')
        t0 = time.time(); pg.focus('#ta'); pg.keyboard.press('Meta+p')
        watch('д', t0, {'палитра после Cmd+P': lambda s: 'new1.txt' in s['files']}, how='Cmd+P'); pg.keyboard.press('Escape'); time.sleep(.4)
    case('д чужой новый файл', c_outside_new)

    def c_outside_commit():
        quiet(); t0 = time.time(); git('add', '-A'); git('commit', '-qm', 'ext')
        watch('е', t0, {'метка: без флагов, ⇡2': lambda s: '[' not in s['label'] and '⇡2' in s['label'], 'радар пуст': lambda s: s['radar'] == '', 'пометки текущей вкладки сняты': lambda s: s['marks'] == 0}, how='git add -A; git commit извне')
        t0 = time.time(); tab(2); watch('е', t0, {'пометки вкладки, на которую переключились': lambda s: s['cur'] == 'b.ts' and s['marks'] == 0}, how='Alt+2'); tab(1)
    case('е чужой коммит извне', c_outside_commit)

    def c_stash():
        outside('a.ts', '// STASH\n'); watch('ж', time.time(), {'(подготовка) правка видна': lambda s: 'STASH' in s['text'] and '!' in s['label']}, how='запись извне')
        quiet(); t0 = term('git stash -q')
        watch('ж', t0, {'метка: $, без !': lambda s: '$' in s['label'] and '!' not in s['label'], 'радар пуст': lambda s: s['radar'] == '', 'текст вернулся': lambda s: 'STASH' not in s['text'], 'пометки сняты': lambda s: s['marks'] == 0}, how='git stash в терминале')
        quiet(); t0 = term('git stash pop -q')
        watch('ж', t0, {'метка: !, без $': lambda s: '!' in s['label'] and '$' not in s['label'], 'радар: a.ts': lambda s: 'a.ts:M' in s['radar'], 'текст': lambda s: 'STASH' in s['text'], 'пометки': lambda s: s['marks'] > 0}, how='git stash pop в терминале')
        git('commit', '-qam', 'st'); time.sleep(5)
    case('ж git stash в терминале', c_stash)

    def c_focus():
        quiet(); hidden(True); w_event('blur'); time.sleep(.5); outside('c.ts', '// AWAY\n'); outside('a.ts', '// AWAY_A\n'); time.sleep(6)
        s = signs(); print(f"  з · пока вкладка скрыта 6 с: метка «{s['label']}», радар «{s['radar']}», текст дошёл: {'AWAY_A' in s['text']}  сокет: {took()}")
        t0 = time.time(); hidden(False); w_event('focus')
        watch('з', t0, {'радар: c.ts': lambda s: 'c.ts:M' in s['radar'], 'метка: !': lambda s: '!' in s['label'], 'текст открытого файла': lambda s: 'AWAY_A' in s['text'], 'пометки': lambda s: s['marks'] > 0}, how='вкладка была скрыта, вернулась (visibilitychange + focus)')
        quiet(); w_event('blur'); time.sleep(.3); t0 = time.time(); git('commit', '-qam', 'away')
        ok = watch('з', t0, {'без фокуса (окно видно): метка без !': lambda s: '!' not in s['label'], 'без фокуса: радар пуст': lambda s: s['radar'] == '', 'без фокуса: пометки сняты': lambda s: s['marks'] == 0}, how='коммит извне, окно видно, фокус в другом окне')
        t0 = time.time(); w_event('focus'); watch('з', t0, {'после focus: метка без !, радар пуст, пометок 0': lambda s: '!' not in s['label'] and s['radar'] == '' and s['marks'] == 0}, how='событие focus')
    case('з возврат фокуса после правок извне', c_focus)

    def c_commit_window():
        outside('n2.txt', 'two\n', 'w'); time.sleep(5); quiet(.5)
        pg.click('#cmBtn'); wait(pg, "!$('cm').hidden", 'the commit window', 5); time.sleep(2); s = signs(); print('  и · окно открыто:', s['cm'], ' //', s['cmHead'][:100], ' сокет:', took())
        t0 = time.time(); outside('n3.txt', 'three\n', 'w')
        watch('и', t0, {'новый файл извне в списке окна': lambda s: 'n3.txt' in (s['cm'] or '')}, how='запись извне при открытом окне')
        quiet(.5)
        try: t0 = term('git add n3.txt'); how = 'git add в терминале при открытом окне'
        except BaseException as e: print('  и · терминал при открытом окне не принял команду:', str(e)[:120]); t0 = time.time(); git('add', 'n3.txt'); how = 'git add извне (терминал под окном недоступен)'
        s = signs(); print('  и · окно после команды:', 'открыто' if s['cm'] is not None else 'ЗАКРЫЛОСЬ', s['cm'])
        watch('и', t0, {'галочка n3.txt после git add': lambda s: 'n3.txt [x]' in (s['cm'] or '')}, how=how)
        quiet(.5); before = signs()
        try:
            pg.evaluate("() => { ta.focus(); ta.setSelectionRange(0, 0); }"); pg.keyboard.type('q'); time.sleep(.4); d = signs(); typed = d['text'].startswith('q')
            t0 = time.time(); pg.keyboard.press('Meta+s')
            if typed and d['cm'] is not None: watch('и', t0, {'сохранённый файл в списке окна': lambda s: 'a.ts' in (s['cm'] or '')}, how='набор и Cmd+S при открытом окне')
            else: print(f"  и · сохранение при открытом окне: набор в редактор {'прошёл' if typed else 'НЕ прошёл (окно держит клавиши)'}; окно {'открыто' if d['cm'] is not None else 'закрылось'}"); rows.append(('и', 'сохранение при открытом окне', None, 'нельзя набрать в редактор под окном — пишу файл извне')); t0 = time.time(); outside('b.ts', '// UNDER\n'); watch('и', t0, {'изменённый файл в списке окна': lambda s: 'b.ts' in (s['cm'] or '')}, how='запись извне вместо сохранения')
        except BaseException as e: print('  и · сохранение:', str(e)[:160])
        quiet(.5); s0 = signs(); print('  и · перед push: метка', s0['label'], ' //', s0['cmHead'][:120])
        try: t0 = term('git commit -qm w && git push -q -u origin HEAD'); how = 'git commit && git push -u в терминале при открытом окне'
        except BaseException as e: print('  и · терминал:', str(e)[:120]); t0 = time.time(); git('commit', '-qm', 'w'); git('push', '-q', '-u', 'origin', 'HEAD'); how = 'git commit; git push -u извне'
        watch('и', t0, {'метка: без ⇡ после push': lambda s: '⇡' not in s['label'], 'список окна: закоммиченные файлы ушли': lambda s: s['cm'] is not None and 'n3.txt' not in s['cm']}, how=how)
        s1 = signs(); print('  и · после push: метка', s1['label'], ' // окно:', s1['cm'], '//', s1['cmHead'][:120]); pg.keyboard.press('Escape'); time.sleep(.5)
    case('и открытое окно коммита', c_commit_window)
    print('\nошибки страницы:', pg.errs[:5] or 'нет')

print('\n| случай | знак | пришло | с | чем |\n|---|---|---|---|---|')
for c, k, sec, how in rows: print(f"| {c} | {k} | {'НЕТ' if sec is None else 'ПОЗДНО' if sec > LATE else 'да'} | {'' if sec is None else f'{sec:.1f}'} | {how} |")
stop(srv); shutil.rmtree(TMP, ignore_errors=True)
