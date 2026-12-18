import asyncio,re,time
from playwright.async_api import async_playwright
url=re.search(r'open:\s+(\S+)',open('/tmp/beacon.log').read()).group(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':1440,'height':810}); await ctx.route(re.compile(r'binance|bybit|open-meteo|bigdatacloud'),lambda r:r.fulfill(status=400,body='{}'))
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); await pg.goto(url); await pg.wait_for_timeout(1500); ev=pg.evaluate; K=pg.keyboard
        st="({lv: cur && cur.lv ? {on: !!cur.lv.on, busy: !!cur.lv.busy, jestBusy: !!cur.lv.jestBusy} : null, notes:[...hl.querySelectorAll('.lv')].map(n=>n.textContent.trim().slice(0,50))})"
        async def wait(label,limit=25):
            t=time.time()
            while time.time()-t<limit:
                s=await ev(st)
                if s['lv'] and s['lv']['on'] and not s['lv']['busy'] and not s['lv']['jestBusy']: break   # by Live's state, not the button's text
                await pg.wait_for_timeout(300)
            print(label,'%.1fs'%(time.time()-t),s)
        await K.type('useEventHandlers'); await pg.wait_for_timeout(400); await K.press('Enter'); await pg.wait_for_timeout(700); await K.press('Meta+l'); await wait('1. ts first:')
        await K.press('Control+p'); await K.type('main.go'); await pg.wait_for_timeout(400); await K.press('Enter'); await pg.wait_for_timeout(700); await K.press('Meta+l'); await wait('2. go:')
        await K.press('Alt+1'); await pg.wait_for_timeout(400); await K.press('Control+End'); await K.type('\n1 //?'); await K.press('Control+s'); await wait('3. back to ts, saved:')
        await K.press('Alt+2'); await pg.wait_for_timeout(300); await K.press('Control+s'); await pg.wait_for_timeout(200); await K.press('Alt+1'); await pg.wait_for_timeout(200); await K.type(' '); await K.press('Control+s'); await wait('4. go saved then ts saved at once:')
        print(errs); await b.close()
asyncio.run(main())
