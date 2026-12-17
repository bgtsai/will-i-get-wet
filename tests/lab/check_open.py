"""打開面板（v1.16.2）：在雲端開真的 Google 地圖。用法：cd tests/lab && python3 check_open.py [腳本] [--shots 目錄]
驗：①地圖畫布剛載入時寬度是 0（還沒排版）→ 排好之後照樣要換色、不留 SVG ②關掉 WebGL 模式 → 打開面板把整條路線移進畫面後，SVG 色帶要用新的級數重畫。"""
import asyncio, io, json, sys
from PIL import Image
from playwright.async_api import async_playwright
args=sys.argv[1:]; shots=args[args.index('--shots')+1] if '--shots' in args else None
path=args[0] if args and not args[0].startswith('--') else '../../will-i-get-wet.user.js'
URL=open('url.txt').read().strip(); SRC=open(path,encoding='utf-8').read(); TOWNS=open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read()
HOOK="        log('WebGL 注入已架設');"
assert SRC.count(HOOK)==1
SRC=SRC.replace(HOOK,HOOK+' window.__T={glr,rt,state};')
D='    function drawSvgRibbon() {\n'
assert SRC.count(D)==1
SRC=SRC.replace(D,D+'        setTimeout(()=>{(window.__SV=window.__SV||[]).push(state.ribbon&&state.ribbon.el.innerHTML?(location.href.match(/,([\\d.]+)z/)||[])[1]:"")},0);\n')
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
LATE="""(()=>{const d=Object.getOwnPropertyDescriptor(Element.prototype,'clientWidth');Object.defineProperty(HTMLCanvasElement.prototype,'clientWidth',{configurable:true,get(){return performance.now()<9000?0:d.get.call(this)}})})();
"""
async def run(br,name,pre,src):
    pg=await br.new_page(viewport={'width':1920,'height':965},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
    await pg.add_init_script(pre+shim+src)
    await pg.goto(URL,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(10000)
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())")
    await pg.wait_for_timeout(12000)
    if shots: await pg.screenshot(path=f'{shots}/{name}.png')
    r=await pg.evaluate("({ok:window.__rrRoute&&__rrRoute.state.everOk,sv:window.__SV||[],n:(document.querySelector('svg[id$=-ribbon]')||{innerHTML:''}).innerHTML.length,url:(location.href.match(/,([\\d.]+)z/)||[])[1]})")
    await pg.close(); return r
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    r=await run(br,'畫布晚排版',LATE,SRC)
    check('畫布晚排版：路線照樣換色、沒有留下 SVG', r['ok'] and r['n']==0, r)
    G="        if (!GM_getValue(KEY_GL, true)) {"
    assert SRC.count(G)==1
    r=await run(br,'不用 WebGL','',SRC.replace(G,'        if (true) {'))
    check('不用 WebGL：移動後 SVG 用新的級數重畫', r['n']>1000 and r['sv'] and r['sv'][-1]==r['url'], r)
    await br.close()
asyncio.run(main())
print('全部通過' if not fails else '失敗：'+'、'.join(fails)); sys.exit(1 if fails else 0)
