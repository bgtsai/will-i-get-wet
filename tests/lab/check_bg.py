"""雲端開真的 Google 地圖，驗背景執行緒色帶（實驗）。用法：cd tests/lab && python3 check_bg.py --shots 目錄 [--mode always|auto]
雲端沒有顯示卡，只看畫得對不對，不看順不順。"""
import asyncio, json, re, sys
from playwright.async_api import async_playwright
A=sys.argv; D=A[A.index('--shots')+1]; MODE=A[A.index('--mode')+1] if '--mode' in A else 'always'
src=open('check_ribbon.py',encoding='utf-8').read()
shim=re.search(r'shim=r"""(.*?)"""%',src,re.S).group(1)%json.dumps(open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read())
SPOOF='for(const C of [self.WebGLRenderingContext,self.WebGL2RenderingContext]){if(!C)continue;const gp=C.prototype.getParameter;C.prototype.getParameter=function(x){if(x===0x9246)return "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)";if(x===0x9245)return "Google Inc. (NVIDIA)";return gp.call(this,x)}};{const g=OffscreenCanvas.prototype.getContext;OffscreenCanvas.prototype.getContext=function(t,o){if(o&&o.failIfMajorPerformanceCaveat)o=Object.assign({},o,{failIfMajorPerformanceCaveat:false});return g.call(this,t,o)}};'
S=open('../../will-i-get-wet.user.js',encoding='utf-8').read(); K="const src = `(()=>{const base"
assert S.count(K)==1; S=S.replace(K,'const src = '+json.dumps(SPOOF)+" + `(()=>{const base")
URL=open('url.txt').read().strip()
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=await br.new_page(viewport={'width':1300,'height':800},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
    pg.on('pageerror',lambda e:print('ERR',str(e)[:200])); pg.on('console',lambda m:'停用' in m.text and print('LOG',m.text[:200]))
    await pg.add_init_script("localStorage.setItem('rrdev:bgRibbon','%s');"%json.dumps(MODE)+shim+S)
    await pg.goto(URL,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(20000)
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())")
    async def st(tag):
        await pg.evaluate("__rrBg.ask()"); await pg.wait_for_timeout(2500); print(tag,json.dumps(await pg.evaluate("__rrBg.state"),ensure_ascii=False)); await pg.screenshot(path=f'{D}/{tag}.png')
    await pg.wait_for_timeout(15000); await st('1_open')
    r=await pg.evaluate("(()=>{const e=document.querySelector('.rr-panel');if(!e)return null;const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()"); print('panel',r)
    if r:
        await pg.mouse.move(r[0]+r[2]*.55,r[1]+103); await pg.wait_for_timeout(800); await pg.mouse.click(r[0]+r[2]*.55,r[1]+103); await pg.wait_for_timeout(22000); await st('2_fly')
        await pg.mouse.move(900,200)
        for _ in range(3): await pg.mouse.wheel(0,-120); await pg.wait_for_timeout(2500)
        await pg.wait_for_timeout(8000); await st('3_zoomin')
    await br.close()
asyncio.run(main())
