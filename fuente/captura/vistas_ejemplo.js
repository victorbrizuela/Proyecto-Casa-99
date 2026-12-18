// Ejemplo de escena para captura.js: espera que cargue el modelo y saca una vista de un depto del 1º piso cortado a 1,45 m
// y otra desde la calle. Cada vista: [nombre, nivel (0 a 5), cámara [x,y,z], punto al que mira [x,y,z], altura de corte o null].
globalThis.VISTAS_ESC = [['depto_A2', 2, [-1.5, 9.5, 8.5], [-6.0, 2.8, 1.0], 4.25], ['calle', 5, [-24, 1.7, 9], [-4, 7, -1], null]];
let t0 = Date.now();
while (!(objs.length > 50 || /No se pudo/.test(document.getElementById('carga').textContent)) && Date.now() - t0 < 100000) await __espera(500);
await __espera(1500);
for (const [nom, niv, cam, tgt, corte] of VISTAS_ESC) {
  const n = document.getElementById('niv'); n.value = niv; n.oninput(); anim = null;
  if (corte !== undefined) { K.v.z = corte; modoK(corte === null ? '' : 'z'); kGrupo.visible = false; }
  await __espera(1500); C.position.set(...cam); T.set(...tgt); C.lookAt(T); C.updateMatrixWorld();
  const t = Date.now(); R.render(S, C);
  console.log(nom, 'llamadas', R.info.render.calls, 'triángulos', R.info.render.triangles, 'ms', Date.now() - t);
  __guardar(__SALIDA.replace(/\.png$/, '') + '_' + nom + '.png');
}
