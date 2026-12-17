// 仿 Google 的 mc0 Worker：WebGL2 畫在交過來的畫布上。每幀上傳 2048 bytes 的鏡頭參數 → 線材質 → 地名材質（黑塊）。
// 鏡頭參數的排法跟真的一樣（第 128 個數字起 clipFromWorld、第 220 個起 世界→地球），世界座標另外轉 45 度。
let gl, line, text, heap = new ArrayBuffer(65536), OFF = 4096, cam, bad = '';
const U = 2 ** 30, c = Math.cos(Math.PI / 4), R = [[c, 0, c], [0, 1, 0], [-c, 0, c]];     // earth = R·world + T
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const mk = (fs) => { const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, '#version 300 es\nin vec2 a;void main(){gl_Position=vec4(a,0.,1.);}')); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p); return p; };
function frame() {
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, foc = 900 * cam.dpr, ppu = 256 * 2 ** cam.z * cam.dpr / U, d = foc / ppu;
  const p = cam.pitch * Math.PI / 180, h = cam.head * Math.PI / 180, f0 = [Math.sin(h), 0, -Math.cos(h)];
  const r = [Math.cos(h), 0, Math.sin(h)], f = [Math.sin(p) * f0[0], -Math.cos(p), Math.sin(p) * f0[2]], u = [Math.cos(p) * f0[0], Math.sin(p), Math.cos(p) * f0[2]];
  const T = [(cam.x - .5) * U - d * f[0], -d * f[1], (cam.y - .5) * U - d * f[2]], F = new Float32Array(heap, OFF, 512);
  const toW = v => [0, 1, 2].map(j => v[0] * R[0][j] + v[1] * R[1][j] + v[2] * R[2][j]);
  const rows = [toW(r.map(x => x * 2 * foc / W)), toW(u.map(x => x * 2 * foc / H)), toW(f.map(x => x * .5)), toW(f)];
  rows.forEach((v, i) => { for (let k = 0; k < 3; k++) F[128 + i + 4 * k] = v[k]; F[140 + i] = 0; });
  for (let i = 0; i < 3; i++) { for (let k = 0; k < 3; k++) F[220 + i + 4 * k] = R[i][k]; F[232 + i] = T[i]; }
  if (bad === 'nan') F.fill(NaN, 128, 236);
  gl.bindBuffer(gl.UNIFORM_BUFFER, ubo); gl.bufferData(gl.UNIFORM_BUFFER, new Uint8Array(heap), gl.DYNAMIC_DRAW, OFF, 2048);
  gl.viewport(0, 0, W, H); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.ALWAYS);
  gl.bindVertexArray(vao); gl.useProgram(line); gl.drawArrays(gl.TRIANGLES, 0, 6);
  gl.useProgram(text); const blend = gl.isEnabled(gl.BLEND), depth = gl.isEnabled(gl.DEPTH_TEST);   /* 腳本在這一刻插隊畫，畫完要還原 */ gl.drawArrays(gl.TRIANGLES, 0, 6);
  const px = new Uint8Array(4); gl.readPixels(Math.round(W * .7), H >> 1, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);   // 地名黑塊要是全黑（狀態有還原才會）
  postMessage({ frames: ++n, label: [...px], blend, depth, err: gl.getError() });
}
let n = 0, ubo, vao, want = false;
const loop = () => { if (want) { want = false; frame(); } };
const ask = () => { want = true; requestAnimationFrame(tick); };
function tick(t) { loop(); if (cam && cam.again) { } }
self.addEventListener('message', e => {
  const d = e.data;
  if (d.__wigw) { postMessage({ leaked: true }); return; }
  if (d.canvas) {
    gl = d.canvas.getContext('webgl2', { preserveDrawingBuffer: false, stencil: true }); ubo = gl.createBuffer(); vao = gl.createVertexArray();
    const b = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([.36, -.04, .44, -.04, .44, .04, .36, -.04, .44, .04, .36, .04]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    line = mk('#version 300 es\nprecision mediump float;uniform sampler2D materialParams_dashTexture;out vec4 o;void main(){o=texture(materialParams_dashTexture,vec2(0.))*0.+vec4(1.);}');
    text = mk('#version 300 es\nprecision mediump float;uniform sampler2D materialParams_GlyphAtlas;out vec4 o;void main(){o=texture(materialParams_GlyphAtlas,vec2(0.))*0.+vec4(0.,0.,0.,1.);}');
  }
  if ('bad' in d) bad = d.bad;
  if (d.cam) cam = d.cam;
  ask();
});
// 靜止時重跑最後一個回呼也要會畫（真的 Google 是這樣）：腳本用這招換內容
const t0 = tick; tick = t => { want = true; t0(t); };
