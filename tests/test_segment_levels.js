// 粗色帶每段線段的級數與交界位置（segmentsAlong、segmentLevels）：node test_segment_levels.js ../will-i-get-wet.user.js [--mutants]
const fs = require('fs');
const acorn = require(require.resolve('acorn', { paths: [process.cwd(), '/home/claude/jstools', ...(process.env.NODE_PATH || '').split(':')] }));
const NAMES = ['segMid', 'routeDist', 'segmentsAlong', 'segmentLevels', 'RT_LV_FLOATS', 'RT_LV_SKIP', 'RT_LV_NA'];
function extract(src) {
    const out = {};
    (function walk(n) {
        if (!n || typeof n !== 'object') return;
        if (n.type === 'FunctionDeclaration' && NAMES.includes(n.id.name)) out[n.id.name] = src.slice(n.start, n.end);
        if (n.type === 'VariableDeclaration') for (const d of n.declarations)
            if (d.id.name && NAMES.includes(d.id.name)) out[d.id.name] = 'const ' + src.slice(d.start, d.end) + ';';
        for (const k in n) { const v = n[k]; Array.isArray(v) ? v.forEach(walk) : (v && typeof v.type === 'string' && walk(v)); }
    })(acorn.parse(src, { ecmaVersion: 2022 }));
    const miss = NAMES.filter(x => !out[x]);
    if (miss.length) throw new Error('抽不到：' + miss);
    return new Function(NAMES.map(x => out[x]).join('\n') + '\nreturn { segmentsAlong, segmentLevels };')();
}
function run(src) {
    const { segmentsAlong, segmentLevels } = extract(src);
    const k = [0.8, 0.4, 17, 16e-7];                         // 1 單位 ＝ 1e-7 世界
    const geo = { pts: [0, 100, 200, 300, 400].map(x => [0.8 + x * 1e-7, 0.4]) };
    const segs = [[0, 0, 40, 0], [80, 0, 120, 0], [120, 0, 80, 0], [140, 0, 180, 0], [280, 0, 320, 0], [0, 0, 50, 50]];
    const idx = Int32Array.from([0, 1, 1, 2, 3, -1]);
    const buf = new ArrayBuffer(segs.length * 20), dv = new DataView(buf);
    segs.forEach((s, i) => s.forEach((v, j) => dv.setInt16(i * 20 + j * 2, v, true)));
    const al = segmentsAlong(new Uint8Array(buf), segs.length, k, geo, idx);
    // 級數：第 0～1 點＝0，第 2～3 點＝2（交界在 100），第 4 點＝無資料（交界在 300）
    const L = segmentLevels([0, 0, 2, 2, 4], geo, idx, al, segs.length), at = i => [...L.slice(i * 4, i * 4 + 4)];
    const eq = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < 1e-3);
    return [
        ['交界在這一段之後：位置大於 1', eq(at(0), [0, 0, 2, 2.5])],
        ['交界在這一段正中間：0.5、前後兩級', eq(at(1).slice(1), [0, 2, 0.5])],
        ['線段跟路線反方向：兩端的級數對調', eq(at(2).slice(1), [2, 0, 0.5])],
        ['交界在這一段之前：位置小於 0', eq(at(3), [2, 0, 2, -1])],
        ['碰到無資料：不漸變，兩端同一級', eq(at(4), [2, 2, 2, 0])],
        ['不是我們路線的線段：標成略過', at(5)[0] === 5],
    ];
}
const src = fs.readFileSync(process.argv[2], 'utf8');
let bad = 0;
for (const [n, ok] of run(src)) { console.log((ok ? '  OK   ' : '  FAIL ') + n); if (!ok) bad++; }
if (bad) { console.log('失敗 ' + bad + ' 項'); process.exit(1); }
console.log('全部通過');
if (process.argv.includes('--mutants')) {
    for (const [name, a, b] of [
        ['不看方向', "dx * vx + dy * vy < 0 ? -1 : 1", "1"],
        ['交界位置沒有從中點換算', "/ len + 0.5", "/ len"],
        ['無資料也漸變', "if (c.from === RT_LV_NA || c.to === RT_LV_NA) continue;", ""],
        ['交界找錯一點', "s: dist[i - 1], from", "s: dist[i], from"],
        ['不挑最近的交界', "if (lo > 0 && s - cuts[lo - 1].s < cuts[lo].s - s) lo--;", ""],
    ]) {
        if (src.split(a).length !== 2) { console.log('  反證沒替換到：' + name); bad++; continue; }
        const caught = run(src.replace(a, b)).some(([, ok]) => !ok);
        console.log((caught ? '  抓到 ' : '  沒抓到 ') + name); if (!caught) bad++;
    }
    process.exit(bad ? 1 : 0);
}
