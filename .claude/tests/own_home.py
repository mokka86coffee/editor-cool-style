# The helper itself: a server started by a scenario never sees the owner's home folder, so nothing is read from or written to the real
# ~/.beacon. The real one is not touched here: a temporary folder stands for the owner's home in HOME and USERPROFILE.
#   python3 .claude/tests/own_home.py
from beacon_test import *

owner = tempfile.mkdtemp(prefix='owner-', dir=TMP); given = tempfile.mkdtemp(prefix='home-', dir=TMP)
binary = build()
MEET = "call('meetssave', {items: [{t: '10:30', name: 'проба'}]}).then(() => 'ok', e => e.message)"
kept = lambda h: os.path.isfile(os.path.join(h, '.beacon', 'meets.json'))
with browser() as br:
    os.environ['HOME'] = os.environ['USERPROFILE'] = owner
    srv = start(binary, project()); pg = page(br, srv.url); ready(pg)
    check('the server without home= saves a meeting', pg.evaluate(MEET) == 'ok')
    check('nothing of it in the home folder of the owner', not os.path.exists(os.path.join(owner, '.beacon')), os.listdir(owner))
    srv = start(binary, project(), home=given); pg = page(br, srv.url); ready(pg)
    check('with home= the meeting is in that folder', pg.evaluate(MEET) == 'ok' and kept(given))
done('own_home')
