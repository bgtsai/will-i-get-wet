"""雲端開真的 Google 地圖，看像素驗粗色帶（v1.16.0）。用法：cd tests/lab && python3 check_ribbon.py [腳本] [--shots 目錄]
驗：①點格子飛到 17 級後色帶有畫出來 ②滑鼠移到面板外「沒有東西的地方」粗色帶會消失、移回來會出現 ③靜止時不會一直重畫
④髮夾彎用的是 Google 的線段 ⑤關閉面板後路線變回 Google 的藍色。全部看截圖的像素，不看旗標。"""
import asyncio, io, json, sys
from PIL import Image
from playwright.async_api import async_playwright
args=sys.argv[1:]; shots=args[args.index('--shots')+1] if '--shots' in args else None
path=args[0] if args and not args[0].startswith('--') else '../../will-i-get-wet.user.js'
URL=open('url.txt').read().strip(); SRC=open(path,encoding='utf-8').read(); TOWNS=open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read()
HOOK="        log('WebGL 注入已架設');"
assert SRC.count(HOOK)==1
SRC=SRC.replace(HOOK,HOOK+' window.__T={glr,rt,nativeCam,focusMapOn,state};')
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
    # 路線左右的光暈：沿著路線取點，往垂直方向 11 px 的像素偏紫（G 比 R、B 低）就算有光暈
    # 取樣的折線跟 Google 的線有小偏移、也會被地名小卡蓋住：正常約 0.43～0.75，沒有粗色帶或縮成一點時 ≤ 0.05，門檻取 0.3
    async def glow(img):
        pts=await pg.evaluate("""(()=>{const g=__T.glr,c=g.lastSceneForTest||g.scene;if(g.scene)g.lastSceneForTest=g.scene;const cam=g.cam,o=[];for(const r of c.runs)for(let i=1;i<r.pts.length;i++){const f=([x,y])=>[960+(x-cam.cx)*cam.S,482.5+(y-cam.cy)*cam.S];const a=f(r.pts[i-1]),b=f(r.pts[i]);const L=Math.hypot(b[0]-a[0],b[1]-a[1]);for(let t=0;t<L;t+=12){const x=a[0]+(b[0]-a[0])*t/L,y=a[1]+(b[1]-a[1])*t/L;if(x<60||x>1800||y<60||y>600)continue;const nx=-(b[1]-a[1])/L,ny=(b[0]-a[0])/L;for(const s of [11,-11])o.push([x+nx*s,y+ny*s])}}return o})()""")
        n=sum(1 for x,y in pts for r,g,b in [img.getpixel((int(x),int(y)))] if r-g>8 and b-g>12)
        return n/max(1,len(pts))
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())")
    await pg.wait_for_timeout(9000)
    r=await pg.evaluate("(()=>{const b=document.querySelector('.rr-panel').getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()")
    await pg.mouse.move(818,r[1]+103); await pg.wait_for_timeout(800); await pg.mouse.click(818,r[1]+103); await pg.wait_for_timeout(8000)
    inside=(1500,r[1]+13); outside=(1500,r[1]-37)
    await pg.mouse.move(*inside); await pg.wait_for_timeout(1200); g_in=await glow(await shot('1_in'))
    await pg.mouse.move(*outside); await pg.wait_for_timeout(1000); g_out=await glow(await shot('2_out'))
    await pg.mouse.move(*inside); await pg.wait_for_timeout(1000); g_back=await glow(await shot('3_back'))
    check('17 級、滑鼠在面板上：路線兩側有光暈', g_in>.3, g_in)
    check('滑鼠移到面板外：光暈消失', g_out<.15, g_out)
    check('移回面板：光暈回來，而且沒有用 SVG 頂著', g_back>.3 and not await pg.evaluate("__T.glr.svgHold"), g_back)
    f0=await pg.evaluate("__T.glr.frame"); await pg.wait_for_timeout(2500)
    f1=await pg.evaluate("__T.glr.frame"); check('靜止時不會一直重畫', f1-f0<=2, f1-f0)
    # 捲滾輪停在帶小數的級數，再移到面板上（會請 Google 重畫）：級數不能被拉回整數（v1.16.x 會 17.3 → 17）
    await pg.mouse.move(960,300)
    for _ in range(2): await pg.mouse.wheel(0,-60); await pg.wait_for_timeout(900)
    Z="Math.log2(__T.glr.cam.S)-8"; z0=await pg.evaluate(Z)
    await pg.mouse.move(*inside); await pg.wait_for_timeout(1500); await pg.mouse.move(*outside); await pg.wait_for_timeout(1500); z1=await pg.evaluate(Z)
    check('移到面板再移開：縮放級數不變、停在帶小數的級數', abs(z1-z0)<.01 and abs(z0-round(z0))>.05, (z0,z1))
    await pg.mouse.move(*inside); await pg.wait_for_timeout(800)
    n0=await pg.evaluate("__T.rt.why.thick||0")
    await pg.evaluate("__T.focusMapOn(25.0624246,121.4787169)"); await pg.wait_for_timeout(6000); await shot('4_hairpin')
    check('髮夾彎：粗色帶是用 Google 的線段畫的', await pg.evaluate("__T.rt.why.thick||0")>n0 and await pg.evaluate("!__T.rt.broken&&!__T.glr.broken"))
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/^關閉$/.test(b.textContent.trim())).forEach(b=>b.click())")
    await pg.mouse.move(*outside); await pg.wait_for_timeout(1500); im=await shot('5_closed')
    blue=sum(1 for q in zip(*[iter(im.crop((600,60,1800,900)).tobytes())]*3) if q[2]>200 and q[0]<100 and q[1]<60)
    check('關閉面板：路線變回 Google 的藍色', blue>1500, blue)
    check('沒有頁面錯誤', not errs, errs)
    await br.close()
asyncio.run(main())
print('全部通過' if not fails else '失敗：'+'、'.join(fails)); sys.exit(1 if fails else 0)
