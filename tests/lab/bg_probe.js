// 背景執行緒換色的實機量測（在使用者 Chrome 用 robots.txt 法載入，Tampermonkey 不會跑）。
// 用法：開 https://www.google.com/robots.txt，在 Console：
//   const B='https://raw.githubusercontent.com/bgtsai/will-i-get-wet/<commit>/'; (0,eval)(await (await fetch(B+'tests/lab/bg_probe.js')).text()); await rrProbe(B,'raw')
// 模式：raw＝Google 原樣（只數幀）、bg＝背景執行緒換固定色、hide＝只擋背景執行緒、script＝目前的腳本、always／auto＝腳本＋背景執行緒畫色帶（常態粗／只有細）。
//   script、always、auto 要先 await rrOpen() 打開面板、等色帶畫出來，再量。結果的 drawn＝這段時間色帶畫了幾次（0 就是沒畫到、不算數）。
// 載好後：await rrRun() 回傳拖曳、滾輪縮放時「地圖真正畫到螢幕」的幀。
(() => {
    const COUNT = P => {   // 數畫到螢幕（不是離屏）的繪製時間
        const F = []; const fbOf = new WeakMap(); const g = P.bindFramebuffer;
        P.bindFramebuffer = function (t, f) { if (t !== 36008) fbOf.set(this, f); return g.call(this, t, f); };
        for (const n of ['drawElementsInstanced', 'drawElements', 'drawArrays', 'drawArraysInstanced']) {
            const o = P[n]; if (!o) continue;
            P[n] = function (...a) { if (!fbOf.get(this) && (!this.canvas || !('clientWidth' in this.canvas) || this.canvas.clientWidth > 0)) { const t = performance.now(); if (!F.length || t - F[F.length - 1] > 3) F.push(t); else F[F.length - 1] = t; } return o.apply(this, a); };
        }
        return F;
    };
    const RECOLOR = `{const P=WebGL2RenderingContext.prototype,ss=P.shaderSource;P.shaderSource=function(s,t){
if(t.includes('variable_interpolatedConsumedColor')&&t.includes('materialParams_dashTexture')&&t.includes('fragColor')){const k=t.lastIndexOf('}');
t=t.slice(0,k)+'\\n{vec4 c=variable_interpolatedColor;float l=dot(c.rgb,vec3(.299,.587,.114));if(c.a>.5&&c.b-c.r>.19&&c.b-c.g>.19&&c.g<.12&&l<.35)fragColor.rgb=(l<.18?vec3(0.0,.8,.1):vec3(1.0,.35,0.0))*fragColor.a;}\\n}';__D.rec=(__D.rec||0)+1}
return ss.call(this,s,t)}}`;
    const PRE = "(()=>{const REAL=%REAL%;const base=new URL(REAL,%ORIGIN%);self.__D={sh:[],calls:{},err:[],fetches:[],inst:[]};\ntry{const L={};for(const k of ['href','origin','protocol','host','hostname','port','pathname','search','hash'])L[k]=base[k];L.toString=()=>base.href;Object.defineProperty(self,'location',{value:L,configurable:true})}catch(e){__D.err.push('loc '+e)}\nconst abs=u=>{try{return typeof u==='string'?new URL(u,base).href:u}catch(e){return u}};\nconst f=self.fetch;self.fetch=function(u,o){__D.fetches.push(String(u&&u.url||u).slice(0,120));return f.call(self,abs(u instanceof URL?u.href:u),o)};\nconst xo=XMLHttpRequest.prototype.open;XMLHttpRequest.prototype.open=function(m,u,...r){__D.fetches.push('x '+String(u).slice(0,120));return xo.call(this,m,abs(String(u)),...r)};\nconst is=self.importScripts;let pol=null;try{pol=trustedTypes.createPolicy('rr-w',{createScriptURL:x=>x})}catch(e){}\nself.importScripts=(...a)=>is.apply(self,a.map(u=>{const s=abs(String(u));return pol?pol.createScriptURL(s):s}));\n/*HOOK*/\nself.addEventListener('error',e=>__D.err.push(String(e.message)));self.__t0=performance.now();\nself.importScripts(base.href);\nself.__t1=performance.now()})();";
    window.rrProbe = async (B, mode, at) => {   // at：從別的位置開始，例如 '25.1069,121.5855,11z'
        const url = (await (await fetch(B + 'tests/lab/url.txt')).text()).trim().replace(/@[^/]*/, x => at ? '@' + at : x);
        window.__rrMode = mode;
        const bgr = mode === 'always' || mode === 'auto';
        localStorage.removeItem('rrdev:bgRibbon'); if (bgr) localStorage.setItem('rrdev:bgRibbon', JSON.stringify(mode));
        const SEND = 'const __F=(' + COUNT + ')(WebGL2RenderingContext.prototype);const __bc=new BroadcastChannel("rrbg");__bc.onmessage=e=>{if(e.data==="take")__bc.postMessage({F:__F.splice(0).map(t=>t+performance.timeOrigin),err:self.__D&&__D.err,rec:self.__D&&__D.rec||0})};';
        if (mode === 'raw' || mode === 'bg' || bgr) {
            const bc = new BroadcastChannel('rrbg'); window.__rrTake = () => new Promise(r => { const h = e => { if (e.data && e.data.F) { bc.removeEventListener('message', h); r(e.data); } }; bc.addEventListener('message', h); bc.postMessage('take'); setTimeout(() => r({ F: [], err: ['沒有回應'] }), 4000); });
            const pre = PRE.replace('/*HOOK*/', () => (mode === 'bg' ? RECOLOR : '') + SEND);
            if (!bgr) window.Worker = new Proxy(window.Worker, { construct(T, a) {
                if (!(a[1] && a[1].name === 'mc0')) return new T(...a);
                let u = URL.createObjectURL(new Blob([pre.replace('%REAL%', () => JSON.stringify(String(a[0]))).replace('%ORIGIN%', () => JSON.stringify(location.href))], { type: 'text/javascript' }));
                try { u = trustedTypes.createPolicy('rr', { createScriptURL: x => x }).createScriptURL(u); } catch (e) {}
                window.__rrInj = (window.__rrInj || 0) + 1; return new T(u, a[1]);
            } });
        } else {
            const F = COUNT(WebGLRenderingContext.prototype);
            window.__rrTake = async () => ({ F: F.splice(0).map(t => t + performance.timeOrigin) });
            if (mode === 'hide') { delete HTMLCanvasElement.prototype.transferControlToOffscreen; Object.defineProperty(window, 'OffscreenCanvas', { value: undefined, configurable: true, writable: true }); }
        }
        let script = '';
        if (mode === 'script' || bgr) {
            const towns = await (await fetch(B + 'tw_town_boundaries_moi1140318.json')).text(); script = await (await fetch(B + 'will-i-get-wet.user.js')).text();
            if (bgr) { const K = 'const src = `(()=>{const base'; if (script.split(K).length !== 2) throw new Error('找不到注入點'); script = script.replace(K, () => 'const src = ' + JSON.stringify(SEND) + ' + `(()=>{const base'); }
            window.GM_info = { script: { version: 'probe' } };
            window.GM_getValue = (k, d) => { const v = localStorage.getItem('rrdev:' + k); return v == null ? d : JSON.parse(v); };
            window.GM_setValue = (k, v) => localStorage.setItem('rrdev:' + k, JSON.stringify(v));
            window.GM_registerMenuCommand = () => {}; window.GM_setClipboard = () => {}; window.GM_getResourceText = () => towns; window.unsafeWindow = window;
            window.GM_xmlhttpRequest = o => { fetch(o.url, { method: o.method || 'GET', headers: o.headers, body: o.data }).then(async r => { const t = await r.text(); o.onload && o.onload({ status: r.status, responseText: t, response: t, finalUrl: r.url }); }).catch(e => o.onerror && o.onerror(e)); return { abort() {} }; };
        }
        const html = await (await fetch(url)).text();
        history.replaceState(null, '', url);
        if (script) (0, eval)(script);
        document.open(); document.write(html); document.close();
        return 'ok ' + html.length;
    };
    const sleep = ms => new Promise(d => setTimeout(d, ms));
    const drawn = async () => { if (!window.__rrBg) return null; __rrBg.ask(); await sleep(400); return (__rrBg.state.stat || {}).drawn || 0; };
    window.rrOpen = async (sec = 40) => {   // 打開面板，等色帶畫出來
        for (let i = 0; i < sec; i++) {
            if (!document.querySelector('.rr-panel')) [...document.querySelectorAll('button')].filter(b => /會淋到雨嗎/.test(b.textContent)).slice(0, 1).forEach(b => b.click());
            await sleep(1000);
            if (document.querySelector('.rr-panel') && (!window.__rrBg || (__rrBg.state.scene && await drawn() > 0))) break;
        }
        return { panel: !!document.querySelector('.rr-panel'), bg: window.__rrBg ? __rrBg.state : null };
    };
    const stat = (F, a, b) => { const t = F.filter(x => x >= a && x <= b), g = t.slice(1).map((x, i) => x - t[i]).sort((p, q) => p - q); return g.length < 5 ? { n: t.length } : { fps: +(t.length / (b - a) * 1000).toFixed(1), mid: +g[g.length >> 1].toFixed(1), p95: +g[Math.floor(g.length * .95)].toFixed(1), max: +g[g.length - 1].toFixed(1), over50: g.filter(x => x > 50).length }; };
    window.rrRun = async () => {
        const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
        const cx = Math.round(innerWidth * .62), cy = Math.round(innerHeight * .5), now = () => performance.now() + performance.timeOrigin;
        const ev = (t, x, y, b) => { for (const [C, n] of [[PointerEvent, t], [MouseEvent, t.replace('pointer', 'mouse')]]) cv.dispatchEvent(new C(n, { bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y, pointerId: 1, pointerType: 'mouse', isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: b })); };
        const out = { mode: window.__rrMode || '頁面現況', vis: document.visibilityState, url0: location.href.split('/@')[1].slice(0, 30), dpr: devicePixelRatio, size: [innerWidth, innerHeight] };
        const take = window.__rrTake || (async () => ({ F: [] })); await take(); const d0 = await drawn();
        for (const k of ['drag', 'zoom']) {
            const a = now(), R = [];
            if (k === 'drag') ev('pointerdown', cx, cy, 1);
            await new Promise(d => { let last = 0; const f = () => { R.push(now()); const t = (now() - a) / 1000; if (t > 5) return d();
                if (k === 'drag') ev('pointermove', cx + 220 * Math.sin(t * 2.2), cy + 120 * Math.sin(t * 1.4), 1);
                else if (t - last > .05) { last = t; cv.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, clientX: cx, clientY: cy, deltaY: Math.floor(t) % 2 ? 40 : -40 })); }
                requestAnimationFrame(f); }; requestAnimationFrame(f); });
            const b = now(); if (k === 'drag') ev('pointerup', cx, cy, 0);
            const r = await take(); out[k] = { map: stat(r.F, a, b), raf: stat(R, a, b) }; out.err = r.err; out.rec = r.rec;
            await new Promise(d => setTimeout(d, 1500));
        }
        out.drawn = d0 === null ? null : await drawn() - d0; out.url1 = location.href.split('/@')[1].slice(0, 30); return out;
    };
    // 路線一直在畫面裡的連續縮放：游標停在 11 級時路線經過的位置，放大 1 秒、縮小 1 秒輪流。要在剛載好、還沒拖過時量。
    window.rrRoute = async (sec = 10) => {
        const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
        const now = () => performance.now() + performance.timeOrigin, x = Math.round(innerWidth * .537), y = Math.round(innerHeight * .257), take = window.__rrTake || (async () => ({ F: [] }));
        const out = { mode: window.__rrMode, url0: location.href.split('/@')[1].slice(0, 30) }; await take(); const d0 = await drawn();
        const a = now(), R = []; let last = 0;
        await new Promise(d => { const f = () => { const n = now(), t = (n - a) / 1000; R.push(n); if (t > sec) return d();
            if (t - last > .05) { last = t; cv.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, clientX: x, clientY: y, deltaY: Math.floor(t) % 2 ? 40 : -40 })); }
            requestAnimationFrame(f); }; requestAnimationFrame(f); });
        const b = now(), r = await take(); out.zoom = { map: stat(r.F, a, b), raf: stat(R, a, b) };
        out.drawn = d0 === null ? null : await drawn() - d0; await sleep(1500); out.url1 = location.href.split('/@')[1].slice(0, 30); return out;
    };
    // 一次量完：路線縮放、拖曳與縮放、往新地方拖。結果放 window.__res
    window.rrAll = () => { window.__res = null; (async () => { const o = await rrOpen2(), r = [o]; r.push(await rrRoute()); r.push(await rrRun()); r.push(await rrFresh(8)); window.__res = r; })().catch(e => { window.__res = 'ERR ' + e; }); };
    const rrOpen2 = async () => { if (window.__rrMode === 'raw') { await sleep(12000); return 'raw'; } const o = await rrOpen(); await sleep(6000); return { panel: o.panel, scene: o.bg && o.bg.scene, broken: o.bg && o.bg.broken }; };
    // 一直往沒看過的地方拖（每一下都要載入新圖磚），再一路縮小放大。沒有攔到繪製時（正式版已載入）只看 raf。
    window.rrFresh = async (sec = 10) => {
        const cv = [...document.querySelectorAll('canvas')].sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
        const now = () => performance.now() + performance.timeOrigin, y0 = Math.round(innerHeight * .85), y1 = Math.round(innerHeight * .15), x0 = Math.round(innerWidth * .5), x1 = x0 + Math.round((y0 - y1) * .55);   // 往西南拖，沿著台灣陸地
        const ev = (t, x, y, b) => { for (const [C, n] of [[PointerEvent, t], [MouseEvent, t.replace('pointer', 'mouse')]]) cv.dispatchEvent(new C(n, { bubbles: true, cancelable: true, composed: true, clientX: x, clientY: y, pointerId: 1, pointerType: 'mouse', isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: b })); };
        const take = window.__rrTake || (async () => ({ F: [] })), out = { mode: window.__rrMode || '頁面現況', url0: location.href.split('/@')[1].slice(0, 30) };
        await take(); const d0 = await drawn();
        for (const k of ['drag', 'zoom']) {
            const a = now(), R = []; let down = false, st = 0, last = 0;
            await new Promise(d => { const f = () => { const n = now(), t = (n - a) / 1000; R.push(n); if (t > sec) { if (down) ev('pointerup', x1, y1, 0); return d(); }
                if (k === 'drag') { if (!down) { down = true; st = t; ev('pointerdown', x0, y0, 1); } else { const q = (t - st) / .8; if (q >= 1) { ev('pointerup', x1, y1, 0); down = false; } else ev('pointermove', x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, 1); } }
                else if (t - last > .05) { last = t; cv.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, clientX: x0, clientY: Math.round(innerHeight / 2), deltaY: t < sec / 2 ? 40 : -40 })); }
                requestAnimationFrame(f); }; requestAnimationFrame(f); });
            const b = now(), r = await take(); out[k] = { map: stat(r.F, a, b), raf: stat(R, a, b) };
            await new Promise(d => setTimeout(d, 2500));
        }
        out.drawn = d0 === null ? null : await drawn() - d0; out.url1 = location.href.split('/@')[1].slice(0, 30); return out;
    };
})();
