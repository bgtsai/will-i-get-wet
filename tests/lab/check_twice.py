"""同一頁裝了兩份（v1.17.0）：後到的要退出並提示，按鈕不能被搶著改。用法：cd tests/lab && python3 check_twice.py [腳本]"""
import re, runpy, sys, asyncio
src = open('check_ribbon.py', encoding='utf-8').read()
a = src.index('"""', 3) + 3; m = src.index('async def main')
g = {'__name__': 'x'}; exec(src[a:m], g)
async def main():
    async with g['async_playwright']() as p:
        br = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await br.new_page(viewport={'width': 1920, 'height': 965}, locale='zh-TW', timezone_id='Asia/Taipei', user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
        await pg.add_init_script(g['shim'] + g['SRC'] + '\n;' + g['SRC'])
        await pg.goto(g['URL'], wait_until='domcontentloaded', timeout=60000); await pg.wait_for_timeout(10000)
        g['check']('有提示裝了兩份', await pg.evaluate("!!document.getElementById('rr-duplicate')"))
        await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())"); await pg.wait_for_timeout(9000)
        g['check']('面板打得開', await pg.evaluate("document.querySelectorAll('.rr-panel').length") == 1)
        n = await pg.evaluate("new Promise(r=>{let n=0;const o=new MutationObserver(m=>n+=m.length);o.observe(document.querySelector('[data-rr-btn]'),{subtree:true,childList:true,attributes:true,characterData:true});setTimeout(()=>{o.disconnect();r(n)},3000)})")
        g['check']('靜止 3 秒按鈕沒有被一直改寫', n < 5, n)
        await br.close()
asyncio.run(main())
print('全部通過' if not g['fails'] else '失敗：' + '、'.join(g['fails'])); sys.exit(1 if g['fails'] else 0)
