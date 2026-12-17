"""點格子飛行時卡頓（v1.16.1）：在雲端開真的 Google 地圖，故意讓畫面停頓、網址晚更新。
用法：cd tests/lab && python3 check_flight.py [腳本] [--shots 目錄]
驗：①飛到後卡 700 ms、網址晚 1.2 秒 ②飛到一半整頁卡 900 ms ③同級跳轉、新畫面晚 1.2 秒才畫出來 ——都不能用舊級數畫出一小圈路線、飛行中不能畫粗色帶、要飛到 17 級、停穩後粗色帶要出來。"""
import asyncio, io, json, sys
from PIL import Image
from playwright.async_api import async_playwright
args=sys.argv[1:]; shots=args[args.index('--shots')+1] if '--shots' in args else None
path=args[0] if args and not args[0].startswith('--') else '../../will-i-get-wet.user.js'
URL=open('url.txt').read().strip(); SRC=open(path,encoding='utf-8').read(); TOWNS=open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read()
HOOK="        log('WebGL 注入已架設');"
assert SRC.count(HOOK)==1
SRC=SRC.replace(HOOK,HOOK+' window.__T={glr,rt,state};')
def I(a,b):
    global SRC
    assert SRC.count(a)==1,a; SRC=SRC.replace(a,b)
# 卡頓：Google 的畫面回呼延後；SVG 頂著時記下網址級數與地圖真正級數；每一幀記下畫什麼
I('                return glr.nativeRaf(function (t) {','                const __n=window.__slow?(f=>setTimeout(()=>glr.nativeRaf(f),window.__slow)):glr.nativeRaf; return __n(function (t) {')
I('    function drawSvgRibbon() {\n','    function drawSvgRibbon() {\n        (window.__SV=window.__SV||[]).push([(location.href.match(/,([\\d.]+)z/)||[])[1],glr.cam?+(Math.log2(glr.cam.S)-8).toFixed(2):-1]);\n')
I('                            let m = rt.overlayMode();','                            let m = rt.overlayMode(); (window.__F=window.__F||[]).push([m,glr.cam?+(Math.log2(glr.cam.S)-8).toFixed(2):-1]);')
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
    x,y=818,r[1]+103
    await pg.evaluate("(()=>{const rs=history.replaceState.bind(history);let tm;history.replaceState=(...a)=>{clearTimeout(tm);tm=setTimeout(()=>rs(...a),1200)}})()")
    async def fly(name,js,yy):
        await pg.mouse.move(x,yy); await pg.wait_for_timeout(1500)
        await pg.evaluate("window.__F=[];window.__SV=[];window.__slow=0"); await pg.evaluate(js); await pg.mouse.click(x,yy)
        await pg.wait_for_timeout(9000); await pg.evaluate("clearInterval(window.__iv);window.__slow=0"); await pg.wait_for_timeout(2000); await shot(name)
        F,sv,z=await pg.evaluate("[__F,__SV,Math.log2(__T.glr.cam.S)-8]")
        k=next((i for i,f in enumerate(F) if f[0] not in('thick','all')),0)   # 起飛前滑鼠停在面板上，本來就該有粗色帶 → 從關掉之後才算
        early=[f for f in F[k:] if f[0] in('thick','all') and f[1]<16.99]
        check(name+'：沒有拿 SVG 頂著',not sv,sv)
        check(name+'：還沒到 17 級前不畫粗色帶',not early,early[:5])
        check(name+'：飛到 17 級',abs(z-17)<.01,z)
        check(name+'：停穩後粗色帶出來',F and F[-1][0]=='thick',F[-3:])
    await fly('飛到後卡頓',"window.__iv=setInterval(()=>{window.__slow=Math.log2(__T.glr.cam.S)-8>16.9?700:0},5)",y)
    for _ in range(5): await pg.mouse.move(900,300); await pg.mouse.wheel(0,400); await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(3000); print('  拉遠到',await pg.evaluate("Math.log2(__T.glr.cam.S)-8"))
    await fly('飛到一半卡頓',"(()=>{let n=0;const z0=Math.log2(__T.glr.cam.S)-8;window.__iv=setInterval(()=>{const z=Math.log2(__T.glr.cam.S)-8;if(z>z0+.2&&z<16.9&&!n++){window.__slow=900;const e=performance.now()+900;while(performance.now()<e);setTimeout(()=>{window.__slow=0},900)}},5)})()",y+60)
    x=700   # 換一欄：同一欄再點是取消固定，不會飛
    # 同級跳轉：Google 馬上說飛完了，但新畫面還沒畫 → 這段時間狀態不能打開粗色帶
    await fly('同級跳轉、畫面晚到',"window.__E=[];window.__c0=__T.glr.cam.cx;window.__t0=performance.now();window.__iv=setInterval(()=>{window.__slow=performance.now()-__t0<1500?1200:0;if(__T.rt.emph&&__T.rt.seenMove)__E.push([Math.round(performance.now()-__t0),__T.glr.cam.cx===__c0]);if(__T.rt.moving)__T.rt.seenMove=1},5)",y+98)
    E=await pg.evaluate("__E"); bad=[e for e in E if e[1]]
    check("同級跳轉：有真的跳過去",E and not E[-1][1],E[-2:]); check("同級跳轉：新畫面出來前沒有打開粗色帶",E and not bad,bad[:4])
    check('沒有頁面錯誤', not errs, errs)
    await br.close()
asyncio.run(main())
print('全部通過' if not fails else '失敗：'+'、'.join(fails)); sys.exit(1 if fails else 0)
