"""拖曳順暢度三組對照：沒腳本／只擋背景執行緒／腳本（面板關）。用法：cd tests/lab && python3 perf_drag.py [腳本]。
注意：「沒腳本」那組地圖在背景執行緒畫，這裡量到的是主執行緒的幀，不是地圖本身的幀。雲端沒有顯示卡，差距會放大。"""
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

DRAG="""async()=>{const cv=[...document.querySelectorAll('canvas')].sort((a,b)=>b.clientWidth*b.clientHeight-a.clientWidth*a.clientHeight)[0];const ev=(t,x,y,b)=>{cv.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,composed:true,clientX:x,clientY:y,pointerId:1,pointerType:'mouse',isPrimary:true,button:t==='pointermove'?-1:0,buttons:b}));cv.dispatchEvent(new MouseEvent(t.replace('pointer','mouse'),{bubbles:true,cancelable:true,composed:true,clientX:x,clientY:y,button:0,buttons:b}))};
const iv=[];let last=performance.now();const T0=last;ev('pointerdown',1000,250,1);await new Promise(d=>{const f=()=>{const n=performance.now();iv.push(n-last);last=n;const t=(n-T0)/1000;if(t>5){d();return}ev('pointermove',1000+300*Math.sin(t*2.2),250+120*Math.sin(t*1.4),1);requestAnimationFrame(f)};requestAnimationFrame(f)});ev('pointerup',1000,250,0);const s=iv.slice(2).sort((a,b)=>a-b);return {fps:+(s.length/5).toFixed(1),mid:+s[s.length>>1].toFixed(1),p95:+s[Math.floor(s.length*.95)].toFixed(1),max:+s[s.length-1].toFixed(1)}}"""
HIDE="try{delete HTMLCanvasElement.prototype.transferControlToOffscreen;Object.defineProperty(window,'OffscreenCanvas',{value:undefined,configurable:true,writable:true})}catch(e){};"
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for name,init in (('完全沒腳本',''),('只擋背景執行緒、沒有腳本',HIDE),('腳本、面板關',shim+SRC)):
        pg=await br.new_page(viewport={'width':1920,'height':965},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
        SPY="(()=>{const G=navigator;try{Object.defineProperty(G,'gpu',{value:G.gpu})}catch(e){};window.__gl={};const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){__gl[t]=(__gl[t]||0)+1;return g.call(this,t,...a)};const o=HTMLCanvasElement.prototype.transferControlToOffscreen;if(o)HTMLCanvasElement.prototype.transferControlToOffscreen=function(){__gl.offscreen=(__gl.offscreen||0)+1;return o.call(this)}})();"
        GPU="const __gp=WebGLRenderingContext.prototype.getParameter;WebGLRenderingContext.prototype.getParameter=function(x){if(x===37445)return'Google Inc. (NVIDIA)';if(x===37446)return'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)';return __gp.apply(this,arguments)};"
        await pg.add_init_script(SPY+GPU+init)
        await pg.goto(URL,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(13000)
        print(name,await pg.evaluate("JSON.stringify(__gl)"),[await pg.evaluate(DRAG) for _ in range(2)]); await pg.close()
    await br.close()
asyncio.run(main())
