import asyncio,re,time
from playwright.async_api import async_playwright
url=re.search(r'open:\s+(\S+)',open('/tmp/beacon.log').read()).group(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':1440,'height':810}); await ctx.route(re.compile(r'binance|bybit|open-meteo|bigdatacloud'),lambda r:r.fulfill(status=400,body='{}'))
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); await pg.goto(url); await pg.wait_for_timeout(1500); await pg.keyboard.press('Escape'); t=time.time(); await pg.keyboard.press('Alt+g'); await pg.wait_for_timeout(2500)
        fr=[f for f in pg.frames if f.url.rstrip('/').endswith('/git')][0]
        st="({fetch:fetchB.textContent, title:chH.textContent.slice(0,30), files:[...document.querySelectorAll('#files .f')].map(f=>f.innerText.replace(/\\s+/g,' ').slice(0,30)), diff:document.querySelectorAll('#diff .dl').length})"
        print('%.1fs after opening, fetch still hanging:'%(time.time()-t),await fr.evaluate(st))
        for i in range(3):
            await fr.evaluate("()=>{ const ev=new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}); window.dispatchEvent(ev); }"); await pg.wait_for_timeout(600); print('  next commit, %.1fs:'%(time.time()-t),await fr.evaluate(st))
        print(errs); await b.close()
asyncio.run(main())
