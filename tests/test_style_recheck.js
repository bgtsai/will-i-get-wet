// 樣式貼圖改過之後，recheckPairs 有沒有抓到「查過的樣式變了」：node test_style_recheck.js ../will-i-get-wet.user.js [--mutants]
const fs = require('fs'), acorn = require('acorn');
function load(src) {
    const out = {}; const ast = acorn.parse(src, { ecmaVersion: 2022 });
    (function w(n) { if (!n || typeof n !== 'object') return; if (n.type === 'FunctionDeclaration' && ['recheckPairs', 'stylePairAt'].includes(n.id.name)) out[n.id.name] = src.slice(n.start, n.end);
        for (const k in n) { const v = n[k]; Array.isArray(v) ? v.forEach(w) : v && typeof v.type === 'string' && w(v); } })(ast);
    return new Function('rt', out.recheckPairs + out.stylePairAt + 'return { recheckPairs, stylePairAt };');
}
function run(src) {
    const rt = { pairs: new Map(), pairRaw: new Map(), styleVer: 0 }, f = load(src)(rt), c = [];
    const st = { gw: 8, gh: 4, ew: 300, eh: 54, G: new Uint8Array(8 * 4 * 4), E: new Uint8Array(300 * 54 * 4), touched: true };
    const setG = (x, y, px, py) => st.G.set([0, px & 255, px >> 8, py], (y * 8 + x) * 4), setE = (px, py, r, v) => st.E.set(v, ((18 * py + r) * 300 + px) * 4);
    setG(1, 2, 260, 1); setE(260, 1, 7, [35, 3, 142, 255]); setE(260, 1, 10, [69, 14, 251, 255]); setG(3, 1, 5, 0);
    const key = (x, y) => x * 65536 + y, q = (x, y) => { const p = f.stylePairAt(st, x, y); rt.pairs.set(key(x, y), p); return p; };
    c.push(['讀得到本體與外框', q(1, 2) === '35.3.142.255/69.14.251.255']); q(3, 1);
    const go = () => { const v = rt.styleVer; st.touched = true; f.recheckPairs(st); return rt.styleVer - v; };
    c.push(['沒變不重判', go() === 0 && go() === 0 && st.touched === false]);
    setE(100, 1, 7, [9, 9, 9, 9]); c.push(['改到沒查過的格子不重判', go() === 0]);
    setE(260, 1, 7, [199, 208, 215, 255]); c.push(['本體色變了要重判', go() === 1 && rt.pairs.get(key(1, 2)) === '199.208.215.255/69.14.251.255']);
    setE(260, 1, 10, [1, 2, 3, 4]); c.push(['外框色變了要重判', go() === 1 && rt.pairs.get(key(1, 2)).endsWith('/1.2.3.4')]);
    setG(1, 2, 5, 0); c.push(['指到別的樣式要重判', go() === 1 && rt.pairs.get(key(1, 2)) === '0.0.0.0/0.0.0.0']);
    c.push(['之後又不重判', go() === 0]);
    return c;
}
const src = fs.readFileSync(process.argv[2], 'utf8'); let bad = 0;
for (const [n, ok] of run(src)) { console.log((ok ? '  OK   ' : '  FAIL ') + n); bad += !ok; }
if (process.argv.includes('--mutants')) for (const [n, f] of [['不看外框', s => s.replace('raw[1] === b', 'true')], ['不看本體', s => s.replace('raw[0] === a', 'true')], ['每次都重判', s => s.replace('if (pNew !== pOld) {', '{')], ['從不重判', s => s.replace('if (changed) rt.styleVer++;\n    }', '}')], ['外框讀錯列', s => s.replace('j2 = j + 12 * st.ew', 'j2 = j')]]) {
    const m = f(src); if (m === src) { console.log('  反證沒替換到：' + n); bad++; continue; }
    const hit = run(m).some(([, ok]) => !ok); console.log((hit ? '  抓到 ' : '  沒抓到 ') + n); bad += !hit;
}
console.log(bad ? '失敗 ' + bad : '全部通過'); process.exit(bad ? 1 : 0);
