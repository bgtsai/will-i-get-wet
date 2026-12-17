"""背景執行緒粗色帶（v1.18.0）：用仿 Google 的 mc0 Worker（fake_mc0.js）驗位置、旋轉、傾斜、標記點、關閉、自我檢查與退回。
用法：python3 test_bg.py ../will-i-get-wet.user.js [--engines chromium,firefox] [--shots 目錄]
Firefox 沒有顯示器時 WebGL 開不起來，用 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1400x900x24 +extension GLX" 跑。"""
import argparse, functools, http.server, io, json, math, pathlib, sys, threading
from PIL import Image
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser(); ap.add_argument('script'); ap.add_argument('--engines',default='chromium,firefox'); ap.add_argument('--shots'); a=ap.parse_args()
HERE=pathlib.Path(__file__).parent; src=pathlib.Path(a.script).read_text(encoding='utf-8')
TAIL="    if (document.readyState === 'loading') {\n        document.addEventListener('DOMContentLoaded', boot);\n    } else {\n        boot();\n    }"
assert src.count(TAIL)==1
src=src.replace(TAIL,"    window.__rr={state,glr,bgr,rt,glLive,glZoom,drawnAt,bgPush,bgWatch,removeRibbon,openSettings,quietBeforeMove,PALETTES};")
SHIM="""window.GM_info={script:{version:'T1'}};window.GM_getValue=(k,d)=>{const v=localStorage.getItem('g:'+k);return v==null?d:JSON.parse(v)};window.GM_setValue=(k,v)=>localStorage.setItem('g:'+k,JSON.stringify(v));
window.GM_registerMenuCommand=()=>{};window.GM_setClipboard=()=>{};window.GM_xmlhttpRequest=()=>{};window.GM_getResourceText=()=>'{}';window.unsafeWindow=window;"""
CW,CH=900,600; LAT,LON,Z=25.05,121.52,15
PAGE="""<!doctype html><meta charset=utf-8><body style="margin:0"><script>
const q=new URLSearchParams(location.search); window.msgs=[]; window.offs='transferControlToOffscreen' in HTMLCanvasElement.prototype;
sessionStorage.loads=+(sessionStorage.loads||0)+1; window.loads=+sessionStorage.loads;
const cv=document.createElement('canvas'); cv.width=%d*devicePixelRatio; cv.height=%d*devicePixelRatio; cv.style.cssText='display:block;width:%dpx;height:%dpx'; document.body.append(cv);
const s=Math.sin(%f*Math.PI/180); window.C={x:(%f+180)/360,y:.5-Math.log((1+s)/(1-s))/(4*Math.PI),z:%d,pitch:0,head:0,dpr:devicePixelRatio};
if(offs&&q.get('m')!=='main'){window.wk=new Worker(q.get('m')==='fatal'?'/broken.js':'/fake_mc0.js',{name:'mc0'});wk.onmessage=e=>msgs.push(e.data);const o=cv.transferControlToOffscreen();wk.postMessage({canvas:o,cam:C},[o]);}
window.setCam=o=>{Object.assign(C,o);wk.postMessage({cam:C})};
</script>"""%(CW,CH,CW,CH,LAT,LON,Z)
class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        n=self.path.split('?')[0]; body,t=(PAGE,'text/html') if n.startswith('/maps') else ((HERE/'fake_mc0.js').read_text(encoding='utf-8') if n=='/fake_mc0.js' else 'throw new Error("boom")','text/javascript')
        b=body.encode(); self.send_response(200); self.send_header('Content-Type',t+'; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self,*x): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{srv.server_port}/maps/dir/a/b/@{LAT},{LON},{Z}z'
fails=[]
def check(n,ok,d=''):
    print(('  OK   ' if ok else '  FAIL ')+n+('' if ok else '  '+str(d)[:500]),flush=True)
    if not ok: fails.append(n)
# 路線：東西向穿過中心（左半第 1 級、右半第 4 級），右端再往北。px 以 15 級計
SCENE="""(mark)=>{const r=__rr,w=(px,py)=>[C.x+px/(256*2**15),C.y+py/(256*2**15)];r.state.active=true;r.state.pageMode='route';
r.glr.scene={runs:[{level:0,pts:[w(-200,0),w(0,0)]},{level:3,pts:[w(0,0),w(150,0),w(150,-150)]}],pal:r.PALETTES.k2,marker:mark?w(...mark):null,geo:r.__g||(r.__g={})};r.bgPush()}"""
def proj(px,py,pitch,head):      # 地面上離中心 (px,py) 的點，在畫面的哪裡（跟 fake_mc0.js 同一個鏡頭，另外寫一份）
    p,h=math.radians(pitch),math.radians(head); e,n=px,-py; side=e*math.cos(h)-n*math.sin(h); fwd=e*math.sin(h)+n*math.cos(h)
    w=900+fwd*math.sin(p); return CW/2+900*side/w, CH/2-900*fwd*math.cos(p)/w
F0,F3=(236,221,248),(95,36,159)
def near(c,t,tol=14): return all(abs(x-y)<=tol for x,y in zip(c,t)) or all(abs(x-y*.72)<=tol for x,y in zip(c,t))
def run(b,name):
    D=a.shots
    def opened(m='',pre='',dpr=1):
        cx=b.new_context(viewport={'width':1000,'height':700},device_scale_factor=dpr); pg=cx.new_page(); pg.errs=[]; pg.on('pageerror',lambda e:pg.errs.append(str(e)))
        cx.add_init_script(SHIM+pre+src); pg.goto(BASE+('?m='+m if m else '')); pg.wait_for_timeout(1200); return cx,pg
    def shot(pg,n):
        x=pg.screenshot()
        if D: pathlib.Path(D,f'{name}_{n}.png').write_bytes(x)
        return Image.open(io.BytesIO(x)).convert('RGB')
    for dpr in (1,2):
        cx,pg=opened(dpr=dpr); g=lambda im,p,d=dpr:im.getpixel((round(p[0]*d),round(p[1]*d)))
        if dpr==1 and not pg.evaluate("msgs.some(m=>m.frames)"): check('測試環境：Worker 畫得出來',False,pg.errs); cx.close(); return
        pg.evaluate(SCENE,None); pg.wait_for_timeout(600); s=pg.evaluate("({...__rrBg.state,z:__rr.glZoom(),at:__rr.drawnAt(%f,%f,%d),live:__rr.glLive(),leaked:msgs.some(m=>m.leaked),lab:msgs.at(-1)})"%(LAT,LON,Z))
        check(f'[{dpr}x] 接上背景執行緒、級數與中心算對',s['ready'] and s['live'] and abs(s['z']-Z)<.01 and s['at'] and not s['broken'],s)
        im=shot(pg,f'flat{dpr}x'); P=lambda x,y:proj(x,y,0,0)
        check(f'[{dpr}x] 靜止時送內容，不用動地圖就畫出來，顏色與位置對',near(g(im,P(-120,0)),F0) and near(g(im,P(80,0)),F3) and near(g(im,P(150,-100)),F3),[g(im,P(-120,0)),g(im,P(80,0)),g(im,P(150,-100))])
    check('地名蓋在色帶上、Google 的狀態有還原、沒有 GL 錯誤',s['lab']['label'][:3]==[0,0,0] and s['lab']['err']==0 and s['lab']['depth'] and not s['lab']['blend'] and not s['leaked'],s['lab']); cx.close()
    cx,pg=opened(); g=lambda im,p:im.getpixel((round(p[0]),round(p[1]))); pg.evaluate(SCENE,None); pg.wait_for_timeout(400)
    def width(im,c,dx,dy):      # 沿 (dx,dy) 方向量色帶本體有多寬
        n=0
        for k in range(-20,21):
            x=g(im,(c[0]+dx*k,c[1]+dy*k)); n+= x[0]<150 and x[1]<90
        return n
    for pitch,head in ((0,40),(55,0),(55,130)):
        pg.evaluate("o=>setCam(o)",{'pitch':pitch,'head':head}); pg.wait_for_timeout(500); im=shot(pg,f'p{pitch}h{head}')
        pts=[(-120,0,F0),(-60,0,F0),(60,0,F3),(150,-60,F3),(150,-120,F3)]; got=[(g(im,proj(x,y,pitch,head)),c) for x,y,c in pts if abs(proj(x,y,pitch,head)[0]-CW*.7)>40 or abs(proj(x,y,pitch,head)[1]-CH/2)>16]
        check(f'傾斜 {pitch}°、旋轉 {head}°：色帶貼在路線上',len(got)>3 and all(near(*q) for q in got),got)
    # 鏡頭對準往北那一段的中間、拉近 1.5 級：那一段在畫面正中央直直往遠處走，近處離鏡頭 766、遠處 1034
    pg.evaluate("window.X0=C.x;window.Y0=C.y;setCam({pitch:60,head:0,z:16.5,x:X0+150/(256*2**15),y:Y0-75/(256*2**15)})"); pg.wait_for_timeout(500); im=shot(pg,'width')
    w1,w2=[width(im,(CW/2,CH/2-900*d*.5/(900+d*math.sin(math.radians(60)))),1,0) for d in (-155,155)]; st=pg.evaluate("__rrBg.state.cam")
    check('傾斜時遠近一樣粗、回報的中心不變',abs(w1-w2)<=2 and w1>=12 and abs(st['pitch']-60)<.2 and pg.evaluate("Math.hypot(__rr.bgr.cam.x-C.x,__rr.bgr.cam.y-C.y)*256*2**15")<2,(w1,w2,st))
    pg.evaluate("setCam({pitch:0,head:0,z:15,x:X0,y:Y0})"); pg.wait_for_timeout(500)
    b0=pg.evaluate("JSON.stringify(__rr.bgr.build)+__rr.bgr.sent.z"); pg.evaluate(SCENE,[-120,0]); pg.wait_for_timeout(400); im=shot(pg,'mark'); m=g(im,proj(-120,0,0,0))
    check('標記點：畫在那個點上，而且沒有重算整條色帶',max(m)<60 and pg.evaluate("JSON.stringify(__rr.bgr.build)+__rr.bgr.sent.z")==b0,(m,b0))
    n0=pg.evaluate("msgs.at(-1).frames"); pg.evaluate(SCENE,[-120,0]); pg.wait_for_timeout(300); check('內容沒變時不多畫',pg.evaluate("msgs.at(-1).frames")==n0)
    pg.evaluate(SCENE,None); pg.wait_for_timeout(400); check('標記點收掉',near(g(shot(pg,'nomark'),proj(-120,0,0,0)),F0))
    pg.evaluate("setCam({z:16.2})"); pg.wait_for_timeout(500); check('縮放超過半級：重算網格',abs(pg.evaluate("__rr.bgr.sent.z")-16.2)<.01,pg.evaluate("__rr.bgr.sent.z")); pg.evaluate("setCam({z:15})"); pg.wait_for_timeout(400)
    t=pg.evaluate("(async()=>{const t=performance.now();await __rr.quietBeforeMove();__rr.rt.flight=0;return performance.now()-t})()"); check('飛行前不用等重畫',t<60,t)
    # 急彎：色帶本體的每個像素離路線都不能超過半個外框（以前自己拉帶子會戳出毛刺）
    Zg=[(-200,0),(-150,0),(-146,-9),(-140,4),(-134,-12),(-128,6),(-60,0),(-56,-30),(-52,0),(0,0)]
    pg.evaluate(SCENE.replace('[w(-200,0),w(0,0)]','Z.map(p=>w(...p))').replace('(mark)=>{','(Z)=>{const mark=null;__rr.__g={};').replace('level:0','level:3'),Zg); pg.wait_for_timeout(500); im=shot(pg,'hairpin')
    R=Zg+[(150,0),(150,-150)]
    def dist(x,y):
        o=1e9
        for (a0,b0),(a1,b1) in zip(R,R[1:]):
            t=max(0,min(1,((x-a0)*(a1-a0)+(y-b0)*(b1-b0))/((a1-a0)**2+(b1-b0)**2))); o=min(o,math.hypot(x-a0-t*(a1-a0),y-b0-t*(b1-b0)))
        return o
    far=[round(dist(x+.5-CW/2,y+.5-CH/2),1) for x in range(200,560) for y in range(200,360) if (lambda c:c[0]<120 and c[1]<60)(im.getpixel((x,y)))]; far=[v for v in far if v>8.2 or v<0]
    hole=[(x,y) for x in range(255,520) for y in range(260,320) if dist(x+.5-CW/2,y+.5-CH/2)<6 and not(im.getpixel((x,y))[1]<90)]
    check('急彎沒有毛刺、也沒有缺口',not far and not hole,(len(far),max(far or [0]),hole[:5]))
    pg.evaluate('__rr.__g={}'); pg.evaluate(SCENE,None); pg.wait_for_timeout(300)
    pg.evaluate("__rr.removeRibbon()"); pg.wait_for_timeout(400); im=shot(pg,'closed'); check('關閉面板：地圖上擦乾淨',g(im,proj(-120,0,0,0))==(255,255,255) and g(im,proj(80,0,0,0))==(255,255,255))
    pg.evaluate(SCENE,None); pg.wait_for_timeout(400); check('再打開：畫回來',near(g(shot(pg,'reopen'),proj(80,0,0,0)),F3))
    pg.wait_for_timeout(9000); check('位置對得上時自我檢查不誤判',pg.evaluate("!__rr.bgr.why && __rr.bgr.checkedAt>0 && __rr.bgr.miss===0"),pg.evaluate("[__rr.bgr.why,__rr.bgr.checkedAt,__rr.bgr.miss]")); check('沒有頁面錯誤',not pg.errs,pg.errs)
    # 設定
    opt=pg.evaluate("(()=>{__rr.openSettings();const s=document.querySelector('select[name=ribbonMode]');return [s.value,s.options.length]})()"); check('設定：預設是粗色帶一直顯示，三種可選',opt==['always',3],opt)
    if D: shot(pg,'settings')
    pg.evaluate("(()=>{document.querySelector('select[name=ribbonMode]').value='line';document.querySelector('[data-rr-save]').click()})()"); pg.reload(); pg.wait_for_timeout(800)
    check('設定改成舊做法：重新整理後地圖退回主執行緒',pg.evaluate("!offs && !__rr.bgr.on && GM_getValue('bgRibbon')===false && GM_getValue('glRibbon')===true")); cx.close()
    # 退回
    FAIL="GM_getValue('bgRibbonFail',null)"
    cx,pg=opened(); pg.evaluate(SCENE,None); pg.wait_for_timeout(300); pg.evaluate("setCam({x:C.x+200/(256*2**15)})"); pg.wait_for_timeout(13000); s=pg.evaluate(f"[__rr.bgr.why,__rr.glLive(),{FAIL}]")
    check('鏡頭位置跟網址對不上：停用並記下來',('對不上' in s[0]) and s[1] is False and s[2] and s[2]['ver']=='T1',s); im=shot(pg,'mismatch'); check('停用後地圖上沒有殘留',all(g(im,(x,y))==(255,255,255) for x,y in ((130,300),(330,300),(400,200))))
    pg.reload(); pg.wait_for_timeout(800); check('下次開頁面：改用舊做法',pg.evaluate("!offs && !__rr.bgr.on && !!__rr.bgr.lastFail"))
    pg.evaluate("(()=>{const f=GM_getValue('bgRibbonFail');f.at-=8*86400e3;GM_setValue('bgRibbonFail',f)})()"); pg.reload(); pg.wait_for_timeout(800); check('過了 7 天：再試一次',pg.evaluate("offs && __rr.bgr.ready"))
    pg.evaluate("GM_setValue('bgRibbonFail',{ver:'T0',at:Date.now(),why:'x'})"); pg.reload(); pg.wait_for_timeout(800); check('腳本換版：再試一次',pg.evaluate("offs && __rr.bgr.ready")); cx.close()
    cx,pg=opened(); pg.evaluate("wk.postMessage({bad:'nan'})"); pg.wait_for_timeout(500); s=pg.evaluate(f"[__rr.bgr.why,__rr.glr.broken,!!{FAIL}]"); check('鏡頭參數看不懂：停用',bool(s[0]) and bool(s[1]) and s[2],s); cx.close()
    cx,pg=opened('fatal'); pg.wait_for_timeout(1500); s=pg.evaluate(f"[loads,offs,__rr.bgr.on,{FAIL}]"); check('Google 的背景程式載入失敗：只重新整理一次、改用舊做法',s[0]==2 and s[1] is False and s[2] is False and bool(s[3]),s); cx.close()
    cx,pg=opened('main'); pg.evaluate(SCENE,None); pg.wait_for_timeout(17000); e=pg.evaluate("__rr.bgr.why"); pg.wait_for_timeout(6000); s=pg.evaluate("__rr.bgr.why"); check('Google 沒把地圖交給背景執行緒：20 秒後停用（17 秒時還沒）',e=='' and bool(s),(e,s)); cx.close()
with sync_playwright() as p:
    for e in a.engines.split(','):
        print('==',e); o={'args':['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']} if e=='chromium' else {'headless':False,'firefox_user_prefs':{'webgl.force-enabled':True,'webgl.out-of-process':False,'gfx.webrender.software':True}}
        b=getattr(p,e).launch(**o); run(b,e); b.close()
print('全部通過' if not fails else f'失敗 {len(fails)}'); sys.exit(1 if fails else 0)
