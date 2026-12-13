# D40: the scene comes back after the WebGL context is lost and restored (sleep, a monitor change), without a reload.
#   python3 .claude/tests/d40.py
import pathlib
from beacon_test import *

# draws one frame and reads the centre of the lower part in the same task, before the buffer is handed to the screen
PIX = "(() => { drawFrame(performance.now()); drawFrame(performance.now() + 16); const p = new Uint8Array(4); gl.readPixels(glC.width >> 1, glC.height >> 2, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); return p[0] + p[1] + p[2]; })()"
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    check('the draft opens with a scene drawn', waits(pg, "/Vela Sahar/.test($('ta').value) && !!gl && !gl.isContextLost()", 'the draft') and ev(pg, PIX) > 0, pg.errs)
    ev(pg, "window.__lc = gl.getExtension('WEBGL_lose_context'); __lc.loseContext()")
    check('the context is lost', waits(pg, "gl.isContextLost()", 'context lost'))
    ev(pg, "__lc.restoreContext()")
    check('the context comes back', waits(pg, "!gl.isContextLost()", 'context restored'))
    time.sleep(.3)
    check('the scene is drawn again after the context comes back', ev(pg, "!!gl.getParameter(gl.CURRENT_PROGRAM)") and ev(pg, PIX) > 0, ev(pg, PIX))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('d40')
