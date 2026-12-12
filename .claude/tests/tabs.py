import asyncio,re
from playwright.async_api import async_playwright
url=re.search(r'open:\s+(\S+)',open('/tmp/beacon.log').read()).group(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        ctx=await b.new_context(viewport={'width':1440,'height':810}); await ctx.route(re.compile(r'binance|bybit'),lambda r:r.fulfill(status=400,body='{}'))
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(url); await pg.wait_for_timeout(1800); ev=pg.evaluate; K=pg.keyboard.press; T=pg.keyboard.type
        tabs="[...document.querySelectorAll('.tab[data-i]')].map(t=>t.firstChild.textContent+'|'+t.lastChild.textContent+(t.classList.contains('on')?' *':'')+(t.classList.contains('dirty')?' !':''))"
        first=True
        for f in ('src/a/grid/index.js','src/b/grid/index.js','web index.js','WithGridSelection.tsx'):
            if not first: await K('Control+p')
            first=False; await T(f.split(' ')[-1] if ' ' in f else f); await pg.wait_for_timeout(300); await K('Enter'); await pg.wait_for_timeout(500); print(await ev(tabs))
        el1=await ev("document.querySelector('.tab').__proto__ && 1"); await ev("window.__t=document.querySelector('.tab')")
        await T('x'); await pg.wait_for_timeout(200); print('typing keeps the same elements:',await ev("window.__t===document.querySelector('.tab')"), await ev(tabs))
        await K('Alt+1'); await pg.wait_for_timeout(100); print('switch: sweep on first:',await ev("document.querySelector('.tab').classList.contains('sw')")); await pg.wait_for_timeout(500); await pg.screenshot(path='/home/claude/tabs.png',clip={'x':0,'y':0,'width':760,'height':420})
        await pg.locator('.tab[data-i="1"]').click(); await pg.wait_for_timeout(200); print('side/dg:',await ev("[Math.round(side.getBoundingClientRect().bottom), dg.style.clipPath, Math.round(document.querySelector('.tab').getBoundingClientRect().right), Math.round(ed.getBoundingClientRect().left), [...side.querySelectorAll(':scope > button')].map(b=>b.textContent).join('|')]")); print('tab box / code top:',await ev("[Math.round(document.querySelector('.tab').getBoundingClientRect().top),Math.round(document.querySelector('.tab').getBoundingClientRect().bottom),Math.round(ed.getBoundingClientRect().top)]")); print('click 2nd:',await ev(tabs)); await K('Alt+w'); await pg.wait_for_timeout(500); print('closed:',await ev(tabs),'| stray:',await ev("document.querySelectorAll('.tab').length"))
        print('errors',errs); await b.close()
asyncio.run(main())
