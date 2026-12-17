"""雲端開真的 Google 地圖，驗背景執行緒粗色帶（Chromium）。用法：cd tests/lab && python3 check_bg.py [--shots 目錄]，約 3 分鐘。
雲端沒有顯示卡，只看畫得對不對，不看順不順。像素檢查：沿路線取樣，畫面上要是色帶的顏色、看不到 Google 的藍色。"""
import asyncio, io, json, re, sys, tempfile
from PIL import Image
from playwright.async_api import async_playwright
A=sys.argv; D=A[A.index('--shots')+1] if '--shots' in A else tempfile.mkdtemp()
src=open('check_ribbon.py',encoding='utf-8').read()
shim=re.search(r'shim=r"""(.*?)"""%',src,re.S).group(1)%json.dumps(open('../../tw_town_boundaries_moi1140318.json',encoding='utf-8').read())
SPOOF='for(const C of [self.WebGLRenderingContext,self.WebGL2RenderingContext]){if(!C)continue;const gp=C.prototype.getParameter;C.prototype.getParameter=function(x){if(x===0x9246)return "ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)";if(x===0x9245)return "Google Inc. (NVIDIA)";return gp.call(this,x)}};{const g=OffscreenCanvas.prototype.getContext;OffscreenCanvas.prototype.getContext=function(t,o){if(o&&o.failIfMajorPerformanceCaveat)o=Object.assign({},o,{failIfMajorPerformanceCaveat:false});return g.call(this,t,o)}};'
k="if(!localStorage.getItem('rrdev:bgRibbon'))localStorage.setItem('rrdev:bgRibbon','false');"; assert shim.count(k)==1; shim=shim.replace(k,"localStorage.removeItem('rrdev:bgRibbon');")      # 其他測試驗舊做法，這支驗預設
S=open('../../will-i-get-wet.user.js',encoding='utf-8').read(); K="const src = `(()=>{const base"
assert S.count(K)==1; S=S.replace(K,'const src = '+json.dumps(SPOOF)+" + `(()=>{const base")
H="        log('背景執行緒注入已架設');"; assert S.count(H)==1; S=S.replace(H,H+' window.__T={glr,bgr,state,rt};')
URL=open('url.txt').read().strip(); fails=[]
def check(n,ok,d=''):
    print(('  OK   ' if ok else '  FAIL ')+n+('' if ok else '  '+str(d)),flush=True)
    if not ok: fails.append(n)
W,HH=1300,800
blue=lambda im:sum(n for n,(r,g,b) in im.crop((40,80,1240,500)).getcolors(1<<24) if b>225 and r<90 and g<30 or b-g>60 and r<45 and g<20)      # 亮藍本體＋深藍外框
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg=await br.new_page(viewport={'width':W,'height':HH},locale='zh-TW',timezone_id='Asia/Taipei',user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36')
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.add_init_script(shim+S)
    await pg.goto(URL,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(20000)
    async def shot(n):
        b=await pg.screenshot(); open(f'{D}/{n}.png','wb').write(b); return Image.open(io.BytesIO(b)).convert('RGB')
    async def st():
        await pg.evaluate("__rrBg.ask()"); await pg.wait_for_timeout(900); return await pg.evaluate("(()=>{const s=__rrBg.state;return {...s,svg:document.querySelectorAll('#rr-ribbon path').length,href:location.href.match(/@[^/]+/)+'',miss:__T.bgr.miss}})()")
    b0=blue(await shot('0_before')); check('開面板前看得到 Google 的藍色路線',b0>300,b0)
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())")
    await pg.wait_for_timeout(15000); s=await st(); b1=blue(await shot('1_open'))
    check('開面板：色帶畫在地圖裡、沒有用 SVG',s['ready'] and s['stat']['drawn']>0 and not s['svg'] and not s['why'],s); check('開面板：看不到藍色',b1<b0*.1,(b0,b1))
    r=await pg.evaluate("(()=>{const b=document.querySelector('.rr-panel').getBoundingClientRect();return [b.x,b.y,b.width,b.height]})()")
    await pg.mouse.move(r[0]+r[2]*.55,r[1]+103); await pg.wait_for_timeout(800)
    m=await pg.evaluate("[!!__T.glr.scene.marker,__T.bgr.sent.mk!=='',JSON.stringify(__T.bgr.build)]"); check('滑鼠在格子上：標記點有送過去',m[0] and m[1],m)
    await pg.mouse.click(r[0]+r[2]*.55,r[1]+103); await pg.wait_for_timeout(20000); s=await st(); b2=blue(await shot('2_fly')); print('     網格[頂點數, 毫秒]',s['build'],'鏡頭',s['cam'],s['href'])
    check('點格子飛到 17 級：看不到藍色、鏡頭跟網址一致',abs(s['cam']['z']-17)<.05 and b2<b0*.1 and s['miss']==0 and not s['why'],(b2,s))
    await pg.mouse.move(900,60); await pg.wait_for_timeout(1500); check('滑鼠離開：標記點收掉',await pg.evaluate("__T.bgr.sent.mk===''"))
    press=lambda t:pg.evaluate("t=>[...document.querySelectorAll('.rr-panel button')].find(b=>b.textContent.trim()===t).click()",t)
    n=lambda im:sum(c for c,(r,g,b) in im.crop((40,80,1240,500)).getcolors(1<<24) if r-g>10 and b-r>4 and b-g>24 and g<235 and not(b>225 and r<90))      # 紫色系（捷運線、地名也有一些，關掉後不會歸零）
    v0=n(await shot('2c')); await press('收合'); await pg.wait_for_timeout(1500); v1=n(await shot('2d_collapsed')); check('收合面板：粗色帶還在',v0>800 and v1>v0*.8,(v0,v1))
    await press('關閉'); await pg.wait_for_timeout(2500); im=await shot('2e_closed'); check('關閉面板：色帶擦掉、Google 的藍線回來',n(im)<v0*.7 and blue(im)>b0*.3 and not await pg.evaluate('!!__T.bgr.sent'),(v0,n(im),blue(im)))
    u=re.sub(r'/data=!','/data=!3m1!1e3!',URL); assert u!=URL; await pg.goto(u,wait_until='domcontentloaded',timeout=60000); await pg.wait_for_timeout(20000)
    await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/會淋到雨嗎/.test(b.textContent)).forEach(b=>b.click())"); await pg.wait_for_timeout(14000); s=await st(); await shot('3_satellite')
    check('衛星檢視：照樣畫在地圖裡',s['ready'] and s['stat']['drawn']>0 and not s['svg'] and not s['why'],s)
    check('沒有頁面錯誤',not [e for e in errs if 'rr' in e or 'wigw' in e],errs)
    await br.close()
asyncio.run(main()); print('全部通過' if not fails else f'失敗 {len(fails)}'); sys.exit(1 if fails else 0)
