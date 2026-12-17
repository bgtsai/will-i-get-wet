"""在 Firefox 開真的 Google 地圖，看換色有沒有真的生效（v1.17.2；以前只在 Chrome 驗過，Firefox 整個停擺沒發現）。
用法：cd tests/lab && LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1700x1000x24 +extension GLX" python3 check_firefox.py [腳本] [--profile 目錄]
要先：playwright install firefox；apt 裝 libegl1 libgl1-mesa-dri libglx-mesa0 xvfb。
連線經過代理時，用 certutil 把代理的憑證放進 --profile 那個目錄（不要關掉憑證檢查）。約 1 分鐘。"""
import asyncio, io, json, sys, tempfile
from PIL import Image
from playwright.async_api import async_playwright
args=sys.argv[1:]; prof=args[args.index('--profile')+1] if '--profile' in args else tempfile.mkdtemp()
_s=open('perf_drag.py',encoding='utf-8').read(); path=args[0] if args and not args[0].startswith('--') else '../../will-i-get-wet.user.js'
exec(_s[_s.index('URL=open'):_s.index('DRAG=')])     # 共用：網址、腳本、GM 替身、check()
GPU='ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)'
PREFS={'webgl.force-enabled':True,'webgl.disable-fail-if-major-performance-caveat':True,'webgl.out-of-process':False,'gfx.webrender.software':True,
       'webgl.override-unmasked-renderer':GPU,'webgl.override-unmasked-vendor':'Google Inc. (NVIDIA)'}
ST="(()=>{const r=__T.rt,c=__T.state.capturedDirections;return {ok:r.why.ok||0,everOk:r.everOk,cam:!!__T.glr.cam,broken:r.broken||__T.glr.broken,src:c&&c.source,svg:document.querySelectorAll('#rr-ribbon path').length}})()"
def blue(png):   # Google 選中路線的原色（地圖範圍內）
    im=Image.open(io.BytesIO(png)).convert('RGB').crop((40,80,1500,580)); return sum(n for n,(r,g,b) in im.getcolors(1<<24) if b>225 and r<90 and g<30)
async def main():
  async with async_playwright() as p:
    br=await p.firefox.launch_persistent_context(prof,headless=False,viewport={'width':1664,'height':890},locale='zh-TW',timezone_id='Asia/Taipei',firefox_user_prefs=PREFS)
    pg=await br.new_page(); errs=[]; pg.on('pageerror',lambda e:'rr' in str(e) and errs.append(str(e)[:200]))
    await pg.add_init_script(shim+SRC); await pg.goto(URL,wait_until='domcontentloaded',timeout=90000); await pg.wait_for_timeout(18000)
    b0=blue(await pg.screenshot()); check('開面板前：看得到 Google 的藍色路線',b0>1500,b0)
    await pg.evaluate("(()=>{const b=[...document.querySelectorAll('button,a,span,div[role=button]')].filter(e=>e.textContent.trim()==='會淋到雨嗎'&&e.getBoundingClientRect().width>0).pop();b&&b.click()})()"); await pg.wait_for_timeout(14000)
    s=await pg.evaluate(ST); check('抓得到相機、換色有執行、沒有出錯',s['cam'] and s['ok']>0 and s['everOk'] and not s['broken'],s)
    check('路線資料是開頁面時 Google 用的那份',s['src']=='page',s)
    b1=blue(await pg.screenshot()); check('路線換色：藍色不見了',b1<b0*.1,(b0,b1))
    await pg.mouse.move(600,300)
    for _ in range(3): await pg.mouse.wheel(0,-240); await pg.wait_for_timeout(2500)
    b2=blue(await pg.screenshot()); check('放大後還是換色',b2<b0*.1,(b0,b2))
    await pg.mouse.move(500,750); await pg.wait_for_timeout(5000); s=await pg.evaluate(ST); b3=blue(await pg.screenshot())
    check('滑鼠在面板上：粗色帶用 Google 的線段畫，沒有用 SVG 頂著',s['svg']==0 and b3<b0*.1,(s,b3)); check('沒有頁面錯誤',not errs,errs)
    await br.close()
asyncio.run(main()); print('全部通過' if not fails else f'失敗 {len(fails)}'); sys.exit(1 if fails else 0)
