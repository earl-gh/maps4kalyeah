// Pictures with the real shader. node shot.js FOLDER OUT.png W H COLUMNS 'az,el,scale,x,y,z[,lod,mode,time,glow]' ...   mode: 0 look, 1 clay, 2 wire, 3 back faces in red
const { chromium } = require('playwright'), fs = require('fs'); const [dir, out, W, H, cols, ...views] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage(); p.on('console', m => console.log(m.text())); p.on('pageerror', e => console.log(String(e)));
  const tex = ['c', 'n', 'e'].map(k => 'data:image/png;base64,' + fs.readFileSync(`${dir}/berry_${k}.png`).toString('base64')), cube = 'data:image/png;base64,' + fs.readFileSync(`${dir}/berry_i.png`).toString('base64'), mesh = [0, 1].map(i => JSON.parse(fs.readFileSync(`${dir}/lod${i}.json`)));
  await p.evaluate(async ({ tex, cube, mesh, frag, W, H }) => {
    const S = 2, c = document.createElement('canvas'); c.width = W * S; c.height = H * S; const g = c.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true, premultipliedAlpha: false });
    const vs = `#version 300 es
    in vec3 p,n,t;in vec2 u;uniform vec3 uC,uRight,uUp,uEye;uniform vec2 uS;uniform float uPush;out vec3 vP,vN,vT;out vec2 vU;void main(){vP=p;vN=n;vT=t;vU=u;vec3 d=p-uC;gl_Position=vec4(dot(d,uRight)*uS.x,dot(d,uUp)*uS.y,-dot(d,uEye)*.05-uPush,1.);}`;
    const mk = f => { const P = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, f]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); if (!g.getShaderParameter(h, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(h)); g.attachShader(P, h); } ['p', 'n', 't', 'u'].forEach((a, i) => g.bindAttribLocation(P, i, a)); g.linkProgram(P); return P; };
    const main = mk(frag), line = mk(`#version 300 es
    precision highp float;out vec4 o;void main(){o=vec4(.05,.12,.2,1.);}`);
    for (const [i, s] of tex.entries()) { const im = new Image(); im.src = s; await im.decode(); const bmp = await createImageBitmap(im, { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'flipY' }); g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, g.createTexture()); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, bmp); g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR); }
    { const im = new Image(); im.src = cube; await im.decode(); const h = im.height; g.activeTexture(g.TEXTURE3); g.bindTexture(g.TEXTURE_CUBE_MAP, g.createTexture()); for (let i = 0; i < 6; i++) g.texImage2D(g.TEXTURE_CUBE_MAP_POSITIVE_X + i, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, await createImageBitmap(im, i * h, 0, h, h, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })); g.generateMipmap(g.TEXTURE_CUBE_MAP); g.texParameteri(g.TEXTURE_CUBE_MAP, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR); }
    const vao = mesh.map(m => { const v = g.createVertexArray(); g.bindVertexArray(v); [['p', 3], ['n', 3], ['t', 3], ['u', 2]].forEach(([k, n], i) => { g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array(m[k]), g.STATIC_DRAW); g.enableVertexAttribArray(i); g.vertexAttribPointer(i, n, g.FLOAT, false, 0, 0); }); const ib = ['i', 'e'].map(k => { const q = g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, q); g.bufferData(g.ELEMENT_ARRAY_BUFFER, new Uint32Array(m[k]), g.STATIC_DRAW); return q; }); return { v, ib, n: m.i.length, e: m.e.length }; });
    const small = document.createElement('canvas'); small.width = W; small.height = H; const q = small.getContext('2d'); q.imageSmoothingQuality = 'high';
    window.draw = (az, el, sc, x, y, z, lod = 0, mode = 0, time = .7, glow = 1) => {
      const a = az * Math.PI / 180, e = el * Math.PI / 180, E = [Math.sin(a) * Math.cos(e), -Math.cos(a) * Math.cos(e), Math.sin(e)], R = [Math.cos(a), Math.sin(a), 0], U = [E[1] * R[2] - E[2] * R[1], E[2] * R[0] - E[0] * R[2], E[0] * R[1] - E[1] * R[0]];
      let L = [0, 1, 2].map(i => -.72 * R[i] + .60 * [0, 0, 1][i] + .20 * U[i] + .62 * E[i]); const l = Math.hypot(...L); L = L.map(v => v / l);
      g.viewport(0, 0, c.width, c.height); g.clearColor(.62, .625, .63, 1); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); g.enable(g.DEPTH_TEST); mode == 3 ? g.disable(g.CULL_FACE) : g.enable(g.CULL_FACE); const m = vao[lod]; g.bindVertexArray(m.v);
      const use = (P, push) => { g.useProgram(P); const u = n => g.getUniformLocation(P, n); g.uniform3fv(u('uC'), [x, y, z]); g.uniform3fv(u('uRight'), R); g.uniform3fv(u('uUp'), U); g.uniform3fv(u('uEye'), E); g.uniform3fv(u('uL'), L); g.uniform2f(u('uS'), 2 / sc, 2 / sc * W / H); g.uniform1f(u('uPush'), push); g.uniform1f(u('uTime'), time); g.uniform1f(u('uGlow'), glow); g.uniform1f(u('uDebug'), mode);};
      use(main, 0); g.uniform1i(g.getUniformLocation(main, 'uIn'), 3); for (const i of [0, 1, 2]) g.uniform1i(g.getUniformLocation(main, 'u' + ['Col', 'Nor', 'Emi'][i]), i);
      g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, m.ib[0]); const pl = window.plant || 0, A = pl ? 3600 : 0; if (A) g.drawElements(g.TRIANGLES, A, g.UNSIGNED_INT, 0); g.drawElements(g.TRIANGLES, m.n - A - pl * 3, g.UNSIGNED_INT, (A + pl * 3) * 4);
      if (mode == 2) { use(line, .0012); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, m.ib[1]); g.drawElements(g.LINES, m.e, g.UNSIGNED_INT, 0); }
      q.drawImage(c, 0, 0, W, H); return small.toDataURL('image/png');
    };
  }, { tex, cube, mesh, frag: fs.readFileSync(__dirname + '/berry.frag', 'utf8'), W: +W, H: +H });
  await p.evaluate(v => { window.plant = v; }, +(process.env.PLANT || 0));      // leaves out faces on purpose, for the hole check
  const n = views.length; for (let i = 0; i < n; i++) { const u = await p.evaluate(v => window.draw(...v), views[i].split(',').map(Number)); fs.writeFileSync(n > 1 ? out.replace('.png', `.${String(i).padStart(4, '0')}.png`) : out, Buffer.from(u.split(',')[1], 'base64')); }
  await b.close();
  if (n > 1 && +cols) require('child_process').execFileSync('python3', ['-c', `
import sys,os
from PIL import Image
o,c,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);F=[o.replace('.png','.%04d.png'%i) for i in range(n)];I=[Image.open(f).convert('RGB') for f in F];w,h=I[0].size;S=Image.new('RGB',(w*min(c,n),h*-(-n//c)))
for i,m in enumerate(I):S.paste(m,(i%c*w,i//c*h))
S.save(o);[os.remove(f) for f in F]`, out, cols, String(n)]);
})();
