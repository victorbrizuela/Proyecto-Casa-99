// Saca capturas del 3D de la página sin navegador: abre index.html en jsdom, con WebGL por software (headless-gl)
// y canvas 2D (@napi-rs/canvas). Sirve para ver cómo queda un cambio y medir triángulos y llamadas de dibujo.
// Una vez: cd fuente/captura && npm install gl@8 jsdom@24 @napi-rs/canvas   (en Linux hace falta xvfb)
// Uso: xvfb-run -a node captura.js RAIZ_REPO ESCENA.js SALIDA.png [ancho alto]   (CAL=liviana|normal|alta elige la calidad)
// La escena es código que corre dentro de la página (ve objs, R, S, C, T, aplicar, modoK…) y guarda con __guardar(archivo).
const fs = require('fs'), path = require('path');
const { JSDOM, ResourceLoader } = require('jsdom');
class Local extends ResourceLoader { fetch(u, o) { const f = decodeURIComponent(new URL(u).pathname); return Promise.resolve(fs.readFileSync(path.join(RAIZ, f))); } }
const NC = require('@napi-rs/canvas');
const makeGL = require('gl');
const [, , RAIZ, ESC, SAL, Wa, Ha] = process.argv;
const W = +(Wa || 1280), H = +(Ha || 800);
const html = fs.readFileSync(path.join(RAIZ, 'index.html'), 'utf8');
var local = u => { const p = decodeURIComponent(new URL(u, 'http://localhost/').pathname); return path.join(RAIZ, p); };
let GL = null;
const dom = new JSDOM(html, {
  url: 'http://localhost/#3d', runScripts: 'dangerously', pretendToBeVisual: true, resources: new Local(),
  beforeParse(win) {
    Object.defineProperty(win, 'innerWidth', { value: W, configurable: true });
    Object.defineProperty(win, 'innerHeight', { value: H, configurable: true });
    Object.defineProperty(win, 'devicePixelRatio', { value: 1, configurable: true });
    win.screen = { width: W, height: H };
    if (process.env.CAL) win.localStorage.setItem('c99_calidad', process.env.CAL);
    win.TextDecoder = TextDecoder; win.TextEncoder = TextEncoder; win.Response = Response; win.crypto = globalThis.crypto; win.performance.now = () => performance.now();
    win.matchMedia = q => ({ matches: false, media: q, addEventListener() { }, removeEventListener() { }, addListener() { }, removeListener() { } });
    win.ResizeObserver = class { observe() { } unobserve() { } disconnect() { } };
    win.HTMLElement.prototype.scrollIntoView = function () { };
    win.scrollTo = () => { };
    // tamaño de los elementos: el canvas del 3D ocupa toda la ventana
    win.HTMLElement.prototype.getBoundingClientRect = function () { return { left: 0, top: 0, right: W, bottom: H, width: W, height: H, x: 0, y: 0 }; };
    for (const k of ['clientWidth', 'offsetWidth']) Object.defineProperty(win.HTMLElement.prototype, k, { get() { return W; }, configurable: true });
    for (const k of ['clientHeight', 'offsetHeight']) Object.defineProperty(win.HTMLElement.prototype, k, { get() { return H; }, configurable: true });
    // fetch de archivos locales (sin la parte ?v=)
    win.fetch = async u => {
      const f = local(String(u));
      if (!fs.existsSync(f)) return new Response('no', { status: 404 });
      return new Response(fs.readFileSync(f));
    };
    // canvas: 2D con @napi-rs/canvas; WebGL con headless-gl
    const ce = win.HTMLCanvasElement.prototype;
    const nc = el => { const w = el.width || 300, h = el.height || 150; if (!el._nc || el._nc.width !== w || el._nc.height !== h) { el._nc = NC.createCanvas(w, h); el._x = null; } return el._nc; };
    ce.getContext = function (t, attr) {
      if (t === '2d') { const c = nc(this); if (!this._x) { const x = c.getContext('2d'); const di = x.drawImage.bind(x); x.drawImage = (im, ...a) => di(im && (im._nc || im._ni) ? (im._nc || im._ni) : im, ...a); const cp = x.createPattern.bind(x); x.createPattern = (im, r) => cp(im._nc || im._ni || im, r); this._x = x; } return this._x; }
      if (/webgl/.test(t)) {
        if (t === 'webgl2') return null;
        if (!GL) { GL = makeGL(W, H, Object.assign({ preserveDrawingBuffer: true }, attr || {}, { antialias: false })); wrapGL(GL, win); GL.canvas = this; }
        return GL;
      }
      return null;
    };
    ce.toDataURL = function () { return nc(this).toDataURL(); };
    // imágenes: se leen del disco
    const ie = win.HTMLImageElement.prototype;
    Object.defineProperty(ie, 'src', {
      configurable: true, get() { return this._src || ''; }, set(v) {
        this._src = v; const el = this;
        NC.loadImage(fs.readFileSync(local(v))).then(im => { el._ni = im; Object.defineProperty(el, 'width', { value: im.width, configurable: true }); Object.defineProperty(el, 'height', { value: im.height, configurable: true }); Object.defineProperty(el, 'naturalWidth', { value: im.width, configurable: true }); Object.defineProperty(el, 'naturalHeight', { value: im.height, configurable: true }); Object.defineProperty(el, 'complete', { value: true, configurable: true }); el.dispatchEvent(new win.Event('load')); })
          .catch(e => { console.error('img', v, e.message); el.dispatchEvent(new win.Event('error')); });
      }
    });
    win.console.log = (...a) => console.log('[pag]', ...a);
    win.console.warn = (...a) => console.log('[pag warn]', ...a);
    win.console.error = (...a) => console.log('[pag err]', ...a);
    win.addEventListener('error', e => console.log('[pag excepción]', e.message, e.error && e.error.stack && e.error.stack.split('\n').slice(0, 3).join(' | ')));
  }
});
function pix(src, win) {
  // canvas, imagen o ImageBitmap → datos RGBA
  const s = src._nc || src._ni || src;
  const w = s.width, h = s.height; const c = NC.createCanvas(w, h); const x = c.getContext('2d'); x.drawImage(s, 0, 0);
  return { w, h, d: new Uint8Array(x.getImageData(0, 0, w, h).data.buffer) };
}
function wrapGL(gl, win) {
  // los arreglos tipados de la página son de otro "realm": headless-gl no los reconoce; se copian a los de Node
  const conv = a => { if (a && typeof a === 'object' && ArrayBuffer.isView(a) && !(a instanceof globalThis[a.constructor.name])) { return new globalThis[a.constructor.name](a); }
    if (a && typeof a === 'object' && Object.prototype.toString.call(a) === '[object ArrayBuffer]' && !(a instanceof ArrayBuffer)) return new Uint8Array(new win.Uint8Array(a)).buffer;
    if (Array.isArray(a)) return a; return a; };
  const proto = Object.getPrototypeOf(gl);
  for (const k of Object.getOwnPropertyNames(proto)) {
    if (typeof gl[k] !== 'function' || k === 'constructor' || k === 'readPixels') continue;
    const f = gl[k].bind(gl); gl[k] = (...a) => f(...a.map(conv));
  }
  { const rp = gl.readPixels.bind(gl); gl.readPixels = (x, y, w, h, f, t, out) => { if (out instanceof globalThis[out.constructor.name]) return rp(x, y, w, h, f, t, out); const tmp = new globalThis[out.constructor.name](out.length); rp(x, y, w, h, f, t, tmp); out.set(tmp); }; }
  const t2 = gl.texImage2D.bind(gl), ts2 = gl.texSubImage2D.bind(gl);
  let flipY = false, premul = false;
  const pst = gl.pixelStorei.bind(gl);
  gl.pixelStorei = (p, v) => { if (p === gl.UNPACK_FLIP_Y_WEBGL) flipY = !!v; else if (p === gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL) premul = !!v; else pst(p, v); };
  const prep = src => { const { w, h, d } = pix(src, win); if (flipY) { const r = w * 4, o = new Uint8Array(d.length); for (let y = 0; y < h; y++) o.set(d.subarray(y * r, y * r + r), (h - 1 - y) * r); return { w, h, d: o }; } return { w, h, d }; };
  gl.texImage2D = function (...a) {
    if (a.length === 6 && a[5] && typeof a[5] === 'object' && !ArrayBuffer.isView(a[5])) { const { w, h, d } = prep(a[5]); return t2(a[0], a[1], a[2], w, h, 0, a[3], a[4], d); }
    if (a.length === 9 && a[8] && flipY && ArrayBuffer.isView(a[8])) { return t2(...a); }
    return t2(...a);
  };
  gl.texSubImage2D = function (...a) {
    if (a.length === 7 && a[6] && typeof a[6] === 'object' && !ArrayBuffer.isView(a[6])) { const { w, h, d } = prep(a[6]); return ts2(a[0], a[1], a[2], a[3], w, h, a[4], a[5], d); }
    return ts2(...a);
  };
  const ext = gl.getExtension('STACKGL_resize_drawingbuffer');
  gl._resize = (w, h) => ext && ext.resize(w, h);
}
const win = dom.window;
const espera = ms => new Promise(r => setTimeout(r, ms));
function guardar(f) {
  const gl = GL, w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const c = NC.createCanvas(w, h), x = c.getContext('2d'), im = x.createImageData(w, h);
  for (let y = 0; y < h; y++) im.data.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
  // fondo blanco donde es transparente (la página dibuja con alpha sobre el fondo de la página)
  const fondo = NC.createCanvas(w, h), fx = fondo.getContext('2d'); fx.fillStyle = win.__FONDO || '#eef0f2'; fx.fillRect(0, 0, w, h);
  x.putImageData(im, 0, 0); fx.drawImage(c, 0, 0);
  fs.writeFileSync(f, fondo.toBuffer('image/png')); console.log('guardado', f, w + 'x' + h);
}
win.__guardar = guardar; win.__espera = espera; win.__SALIDA = SAL || 'captura.png';
(async () => {
  await espera(500);
  const esc = fs.readFileSync(ESC, 'utf8');
  try { await win.eval('(async()=>{' + esc + '})()'); }
  catch (e) { console.log('ERROR escena', e.stack); }
  process.exit(0);
})();
