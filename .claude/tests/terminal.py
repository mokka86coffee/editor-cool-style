import asyncio,re,os
from playwright.async_api import async_playwright
url=re.search(r'open:\s+(\S+)',open('/tmp/beacon.log').read()).group(1)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page(viewport={'width':1440,'height':810}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(url); await pg.wait_for_timeout(1500); ev=pg.evaluate; K=pg.keyboard.press; T=pg.keyboard.type
        await T('use.ts'); await K('Enter'); await pg.wait_for_timeout(600)
        edr=await ev("ed.getBoundingClientRect().right")
        await K('Alt+t'); await pg.wait_for_timeout(500)
        print('open:',await ev("({hidden:term.hidden, focus:document.activeElement.id, prompt:tmPs.textContent, edRightBefore:%d, edRight:Math.round(ed.getBoundingClientRect().right), termLeft:Math.round(term.getBoundingClientRect().left), cur:getComputedStyle(tmCur).backgroundColor, font:getComputedStyle(term).fontSize+'/'+getComputedStyle(hl).fontSize})"%edr))
        log="[...tmLog.children].map(d=>d.className.replace('tl new','').trim()+'|'+d.textContent)"
        async def run(c,wait=1200):
            await T(c); await K('Enter'); await pg.wait_for_timeout(wait)
        await run('echo привет && pwd'); await run('cd src && ls'); await run('pwd'); await run('ls nope-zzz'); await run("printf 'a\\rprogress 100\\n'; printf '\\033[31mred\\033[0m\\n'")
        for l in await ev(log): print('  ',l)
        print('prompt now:',await ev("tmPs.textContent"))
        # caret mirror
        await T('git status'); await K('ArrowLeft'); await K('ArrowLeft'); await pg.wait_for_timeout(100)
        print('caret:',await ev("[tmA.textContent,tmCur.textContent,tmB.textContent]")); await pg.screenshot(path='/home/claude/term1.png')
        await K('Control+c'); await pg.wait_for_timeout(100); print('ctrl+c clears:',repr(await ev("tmIn.value")))
        # long-running + kill
        await T('sleep 30; echo never'); await K('Enter'); await pg.wait_for_timeout(700); print('busy:',await ev("[term.classList.contains('busy'),tmIn.readOnly]"))
        await K('Control+c'); await pg.wait_for_timeout(1200); print('after kill:',await ev("[term.classList.contains('busy'), tmLog.lastChild.textContent]"), 'sleep left:',os.popen('pgrep -f "sleep 30"|wc -l').read().strip())
        # history
        await K('ArrowUp'); await K('ArrowUp'); print('history up x2:',await ev("tmIn.value")); await K('ArrowDown'); await K('ArrowDown'); print('back to draft:',repr(await ev("tmIn.value")))
        # stream
        await run('for i in 1 2 3; do echo tick $i; sleep 0.3; done',500); print('mid-stream lines:',await ev("tmLog.childElementCount")); await pg.wait_for_timeout(1200)
        # many lines, scroll
        await run('seq 1 400',1500); print('flood:',await ev("({n:tmLog.childElementCount,last:tmLog.lastChild.textContent,atBottom:Math.abs(term.scrollHeight-term.clientHeight-term.scrollTop)<3,h:term.clientHeight,top:term.style.getPropertyValue('--top')})"))
        # esc → editor keeps working, typing goes to code
        await K('Escape'); print('esc focus:',await ev("document.activeElement.id")); await K('Alt+t'); print('alt+t focus:',await ev("document.activeElement.id")); await K('Alt+t'); await pg.wait_for_timeout(200); print('alt+t again hidden:',await ev("[term.hidden,document.activeElement.id,Math.round(ed.getBoundingClientRect().right)]"))
        await K('Alt+t'); await run('clear',300); print('clear:',await ev("tmLog.childElementCount")); await run('git status --short | head -3; echo done'); await pg.screenshot(path='/home/claude/term2.png')
        print('errors',errs); await b.close()
asyncio.run(main())
