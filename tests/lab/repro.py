"""雲端開真的 Google 地圖重現問題。用法：cd tests/lab && python3 repro.py [腳本]（截圖存在目前資料夾，不要 commit）"""
import asyncio, json, sys
from playwright.async_api import async_playwright
URL=open('url.txt').read().strip(); SRC=open(sys.argv[1] if len(sys.argv)>1 else '../../will-i-get-wet.user.js',encoding='utf-8').read(); TOWNS=open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read()
A="        glr.frame++;\n        glr.injectedAt = performance.now();"
assert SRC.count(A)==1
SRC=SRC.replace(A,"(window.__L=window.__L||[]).push([Math.round(performance.now()),mode,gl.__rrFb?'fb':'scr',cam?+Math.log2(cam.S).toFixed(2):null,cam?+cam.cx.toFixed(5):null,rt.moving?1:0,rt.emph?1:0,glr.built?+glr.built.z.toFixed(2):null,glr.tag||'']);if(__L.length>6000)__L.splice(0,2000);\n"+A)
# 相機更新時是不是畫在暫存畫布
B="glr.cam = { cx: p.c[0]"
assert SRC.count(B)==1
SRC=SRC.replace(B,"glr.tag=this.__rrFb?'camfb':'camscr'; "+B)
shim=r"""const __g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,o){if(o&&o.failIfMajorPerformanceCaveat)o=Object.assign({},o,{failIfMajorPerformanceCaveat:false});return __g.call(this,t,o)};
for(const C of [WebGLRenderingContext,window.WebGL2RenderingContext]){if(!C)continue;const gp=C.prototype.getParameter;C.prototype.getParameter=function(x){if(x===0x9246)return "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)";if(x===0x9245)return "Google Inc. (NVIDIA)";return gp.call(this,x)}}
window.GM_info={script:{version:'lab'}};const __T=%s;
if(!localStorage.getItem('rrdev:bgRibbon'))localStorage.setItem('rrdev:bgRibbon','false');window.GM_getValue=(k,d)=>{const v=localStorage.getItem('rrdev:'+k);return v==null?d:JSON.parse(v)};
window.GM_setValue=(k,v)=>localStorage.setItem('rrdev:'+k,JSON.stringify(v));
window.GM_registerMenuCommand=()=>{};window.GM_setClipboard=()=>{};window.GM_getResourceText=()=>__T;window.unsafeWindow=window;
window.GM_xmlhttpRequest=o=>{fetch(o.url,{method:o.method||'GET',headers:o.headers,body:o.data}).then(async r=>{const t=await r.text();o.onload&&o.onload({status:r.status,responseText:t,response:t,finalUrl:r.url})}).catch(e=>o.onerror&&o.onerror(e));return{abort(){}}};
"""%json.dumps(TOWNS)
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=await br.new_page(viewport={'width':1920,'height':965},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
    pg.on('pageerror',lambda e:print('ERR',str(e)[:200]))
    await pg.add_init_script(shim+SRC)
    await pg.goto(URL,wait_until='domcontentloaded',timeout=60000)
    await pg.wait_for_timeout(10000); await pg.screenshot(path='s0.png')
    n=0
    async def dump(tag):
        L=await pg.evaluate("(()=>{const l=window.__L||[];window.__L=[];return l})()")
        z=await pg.evaluate("(location.href.match(/,([\\d.]+)z/)||[])[1]")
        out=[];last=None
        for x in L:
            k=tuple([x[1],x[2],round(x[3],1) if x[3] else None]+x[5:7]+[x[8]])
            if last and last[0]==k: last[1]+=1
            else: last=[k,1,x[0],x[7]]; out.append(last)
        print('##',tag,'url z',z,'n',len(L)); 
        for o in out[-45:]: print('  ',o[2],o[0],'x',o[1],'meshz',o[3])
    await dump('load')
    print(await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).map(b=>{b.click();return 1})"))
    for i in range(6):
        await pg.wait_for_timeout(1500); await pg.screenshot(path=f's1_{i}.png')
    await dump('open')
    # 滑鼠移到第一列（出發）的格子並點下
    r=await pg.evaluate("(()=>{const c=document.querySelector('[id^=rr-panel],.rr-panel');if(!c)return null;const b=c.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()"); print('panel',r)
    y=(r[1]+103) if r else 770
    await pg.mouse.move(818,y); await pg.wait_for_timeout(1500); await pg.screenshot(path='s2_hover.png'); await dump('hover')
    await pg.mouse.click(818,y)
    for i in range(8):
        await pg.wait_for_timeout(700); await pg.screenshot(path=f's3_{i}.png')
    await pg.wait_for_timeout(2500); await pg.screenshot(path='s3_end.png'); await dump('click')
    ST="JSON.stringify({svg:(document.querySelector('#rr-ribbon')||{innerHTML:''}).innerHTML.length,hover:__rrRoute.state.hover,emph:__rrRoute.state.emph})"
    print('on ',await pg.evaluate(ST))
    for k,(x,yy) in enumerate([(500,300),(818,y),(500,300)]):
        await pg.mouse.move(x,yy,steps=8)
        for w in (300,700,2000):
            await pg.wait_for_timeout(w); print(['leave','back','leave2'][k],w,await pg.evaluate(ST))
        await pg.screenshot(path=f'L{k}.png'); await dump(['leave','back','leave2'][k])
    print(await pg.evaluate("document.documentElement.getAttribute('data-rr-log')"))
    print(await pg.evaluate("JSON.stringify({svg:(document.querySelector('#rr-ribbon')||{innerHTML:''}).innerHTML.length,st:(s=>({p:s.patched,b:s.broken,m:s.moving,e:s.emph,ok:s.everOk}))(__rrRoute.state)})"))
    await br.close()
asyncio.run(main())
