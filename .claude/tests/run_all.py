# Every scenario of this folder, one after another: a line for each, the failed ones listed at the end, the exit code 1 when any failed.
#   python3 .claude/tests/run_all.py                    all of them (long)
#   python3 .claude/tests/run_all.py f1 'commit_*'      only these: names or patterns, with or without .py
#   python3 .claude/tests/run_all.py --list [names]     the names, nothing is run
# A scenario that failed is run once more: green the second time counts as passed and is said so. A failure known to come and go without a
# change of the code (FLAKY) is named as such; it still counts as a failure.
import fnmatch, signal
from beacon_test import *

HERE = os.path.dirname(os.path.abspath(__file__))
NOT = {'beacon_test', 'run_all', 'scene_px'}                                  # the helper, this file, and the comparison of pictures, which needs --save or --cmp
FLAKY = {'d101': r'every menu row ends', 'commit_race': r'^FAIL  6:', 'f7': r'', 'f15': r'прокрутка'}   # scenario: the checks that come and go
LIMIT = 900                                                                   # seconds for one scenario: past that it hangs

def once(name):
    """(passed, the result in words, the FAIL lines)."""
    p = subprocess.Popen([sys.executable, os.path.join(HERE, name + '.py')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', env=dict(os.environ, BEACON_PW='1', BEACON_QUIET='1'))
    late = False
    try: out = p.communicate(timeout=LIMIT)[0]
    except subprocess.TimeoutExpired:
        late = True; p.send_signal(signal.SIGINT)                             # as Ctrl+C: the scenario stops its own servers on the way out
        try: out = p.communicate(timeout=20)[0]
        except subprocess.TimeoutExpired:
            p.kill(); out = ''
            with contextlib.suppress(subprocess.TimeoutExpired): out = p.communicate(timeout=10)[0]   # a grandchild may still hold the output
    lines = [l for l in out.splitlines() if l.strip()]; fails = [l for l in lines if l.startswith('FAIL')]
    end = next((l for l in reversed(lines) if re.search(r'\d+ passed, \d+ failed', l)), '')
    if late: return False, f'дольше {LIMIT} с, остановлен', fails
    if not end: return False, 'оборвался: ' + (lines[-1][:200] if lines else 'ничего не напечатал'), fails
    return p.returncode == 0, re.search(r'\d+ passed, \d+ failed.*', end).group(0), fails
def flaky(name, fails): return name in FLAKY and bool(fails) and all(re.search(FLAKY[name], l) for l in fails)

args = [a.removesuffix('.py') for a in sys.argv[1:] if a != '--list']
names = sorted(f[:-3] for f in os.listdir(HERE) if f.endswith('.py') and f[:-3] not in NOT)
wrong = [a for a in args if not fnmatch.filter(names, a)]
if wrong: print('нет такого сценария: ' + ', '.join(wrong)); sys.exit(2)
if args: names = [n for n in names if any(fnmatch.fnmatch(n, a) for a in args)]
if '--list' in sys.argv[1:]: print('\n'.join(names)); sys.exit(0)

bad, shaky, again, skipped, t0 = [], [], [], [], time.time()
for i, name in enumerate(names, 1):
    t = time.time(); ok, says, fails = once(name); word = 'ok'
    if not ok:
        first = fails; ok, says, fails = once(name)
        if ok: again.append(name); word = 'ok со второго раза'; fails = first
        elif flaky(name, fails): shaky.append(name); word = 'УПАЛ (известный мигающий)'
        else: bad.append(name); word = 'УПАЛ'
    if ok and 'skipped' in says: skipped.append(name); word = 'пропущен'
    print(f'[{i}/{len(names)}] {name}: {word} — {says}, {time.time() - t:.0f} с', flush=True)
    for l in fails: print('      ' + l[:220], flush=True)
print(f'\nИтого: {len(names)} сценариев, прошло {len(names) - len(bad) - len(shaky) - len(skipped)}, упало {len(bad) + len(shaky)}, {(time.time() - t0) / 60:.1f} мин')
for what, l in (('упали', bad), ('упали известные мигающие', shaky), ('прошли со второго раза', again), ('пропущены', skipped)):
    if l: print(f'{what}: ' + ' '.join(l))
sys.exit(1 if bad or shaky else 0)
