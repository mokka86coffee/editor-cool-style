import asyncio,re
from playwright.async_api import async_playwright
url=re.search(r'open:\s+(\S+)',open('/tmp/beacon.log').read()).group(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx=await b.new_context(viewport={'width':1440,'height':810}); await ctx.route(re.compile(r'binance|bybit|open-meteo|bigdatacloud'),lambda r:r.fulfill(status=400,body='{}'))
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); await pg.goto(url); await pg.wait_for_timeout(1500); ev=pg.evaluate; K=pg.keyboard
        await K.type('ctx.ts'); await pg.wait_for_timeout(300); await K.press('Enter'); await pg.wait_for_timeout(700)
        st="stick.hidden?'none':[...stick.children].map(s=>s.dataset.l+': '+s.textContent.replace(/^\\d+/,'').trim().slice(0,46))"
        lh=await ev("parseFloat(getComputedStyle(ed).getPropertyValue('--lh'))")
        for top in (0,1,4,9,17,20,33,45,48,52,60):
            await ev(f"document.querySelector('.ed-body').scrollTop={top}*{lh}"); await pg.wait_for_timeout(120); print(f'top line {top+1}:',await ev(st))
            if top==20: await pg.screenshot(path='/home/claude/stick.png',clip={'x':250,'y':30,'width':800,'height':230})
        await ev(f"document.querySelector('.ed-body').scrollTop=20*{lh}"); await pg.wait_for_timeout(150)
        fm=await ev("[getComputedStyle(stick.children[0]).fontSize===getComputedStyle(hl).fontSize, Math.round(stick.children[0].getBoundingClientRect().left)===Math.round(hl.getBoundingClientRect().left), stick.children[0].getBoundingClientRect().height]"); print('same font, same left edge, row height:',fm,lh)
        await pg.click('#stick .sl:nth-child(2)'); await pg.wait_for_timeout(300); print('click on 2nd pinned line ->',await ev("pos.textContent"),'| focus',await ev("document.activeElement.id"))
        await K.press('Control+p'); await K.type('ctx.py'); await pg.wait_for_timeout(300); await K.press('Enter'); await pg.wait_for_timeout(600); await ev(f"document.querySelector('.ed-body').scrollTop=20*{lh}"); await pg.wait_for_timeout(150); print('python:',await ev(st))
        print('errors',errs); await b.close()
asyncio.run(main())
