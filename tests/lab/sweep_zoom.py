"""每一格滾輪掃過各縮放級，比對腳本算的級數與網址，抓「特定比例才畫錯」「級數被拉走」。用法：cd tests/lab && TAG=x python3 sweep_zoom.py [腳本]（約 5 分鐘）。
差一格多半是網址慢一步；差 8 級（256 倍）才是倍率抓錯。不對時截圖存 /tmp/z/。"""
import asyncio, io, json, sys
from PIL import Image
from playwright.async_api import async_playwright
args=sys.argv[1:]; shots=args[args.index('--shots')+1] if '--shots' in args else None
path=args[0] if args and not args[0].startswith('--') else '../../will-i-get-wet.user.js'
URL=open('url.txt').read().strip(); SRC=open(path,encoding='utf-8').read(); TOWNS=open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read()
HOOK="        log('WebGL 注入已架設');"
assert SRC.count(HOOK)==1
SRC=SRC.replace(HOOK,HOOK+' window.__T={glr,rt,state};')
shim=r"""const __g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,o){if(o&&o.failIfMajorPerformanceCaveat)o=Object.assign({},o,{failIfMajorPerformanceCaveat:false});return __g.call(this,t,o)};
for(const C of [WebGLRenderingContext,window.WebGL2RenderingContext]){if(!C)continue;const gp=C.prototype.getParameter;C.prototype.getParameter=function(x){if(x===0x9246)return "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)";if(x===0x9245)return "Google Inc. (NVIDIA)";return gp.call(this,x)}}
window.GM_info={script:{version:'lab'}};const __T=%s;
if(!localStorage.getItem('rrdev:bgRibbon'))localStorage.setItem('rrdev:bgRibbon','false');window.GM_getValue=(k,d)=>{const v=localStorage.getItem('rrdev:'+k);return v==null?d:JSON.parse(v)};
window.GM_setValue=(k,v)=>localStorage.setItem('rrdev:'+k,JSON.stringify(v));
window.GM_registerMenuCommand=()=>{};window.GM_setClipboard=()=>{};window.GM_getResourceText=()=>__T;window.unsafeWindow=window;
window.GM_xmlhttpRequest=o=>{fetch(o.url,{method:o.method||'GET',headers:o.headers,body:o.data}).then(async r=>{const t=await r.text();o.onload&&o.onload({status:r.status,responseText:t,response:t,finalUrl:r.url})}).catch(e=>o.onerror&&o.onerror(e));return{abort(){}}};
"""%json.dumps(TOWNS)

fails=[]
def check(name,ok,detail=''):
    print(('  OK   ' if ok else '  FAIL ')+name+('' if ok else '  '+str(detail)))
    if not ok: fails.append(name)
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=await br.new_page(viewport={'width':1920,'height':965},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.add_init_script(shim+SRC)
    await pg.goto(URL,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(10000)
    async def shot(name):
        b=await pg.screenshot()
        if shots: open(f'{shots}/{name}.png','wb').write(b)
        return Image.open(io.BytesIO(b)).convert('RGB')
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())")
    await pg.wait_for_timeout(9000)
    r=await pg.evaluate("(()=>{const b=document.querySelector('.rr-panel').getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()")
    await pg.mouse.move(818,r[1]+103); await pg.wait_for_timeout(800); await pg.mouse.click(818,r[1]+103); await pg.wait_for_timeout(8000)

    import os; TAG=os.environ['TAG']; bad=[]; seen=[]
    async def look(step):
        await pg.mouse.move(1500,r[1]+13); await pg.wait_for_timeout(1300)
        d=await pg.evaluate("""(()=>{const c=__T.glr.cam,u=+(location.href.match(/,([\\d.]+)z/)||[])[1];return {gl:+(Math.log2(c.S)-8).toFixed(2),url:u,emph:__T.rt.emph,thick:__T.rt.why.thick||0,svg:(document.querySelector('svg[id$=-ribbon]')||{innerHTML:''}).innerHTML.length,frame:__T.glr.frame,shown:__T.glr.shown&&__T.glr.shown.emph}})()""")
        seen.append(d['url']); ok=abs(d['gl']-d['url'])<.06 and d['svg']==0
        if not ok:
            bad.append((step,d)); await pg.screenshot(path=f'/tmp/z/{TAG}_{step}.png')
    print('起點',await pg.evaluate("location.href.match(/@[^/]*/)[0]"))
    n=0
    for direction,delta,count in (('放大',-60,16),('縮小',60,70),('放大',-100,40)):
        for q in range(count):
            await pg.mouse.move(960,300); await pg.mouse.wheel(0,delta); await pg.wait_for_timeout(700); n+=1
            await look(f'{n}')
    z=sorted(set(seen)); print('掃過',len(seen),'次，不同比例',len(z),'範圍',z[0],z[-1]); print('不對的',len(bad)); 
    for b in bad[:25]: print(b)
    await br.close()
asyncio.run(main())
print('全部通過' if not fails else '失敗：'+'、'.join(fails)); sys.exit(1 if fails else 0)
