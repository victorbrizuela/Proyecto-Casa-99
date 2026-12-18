# Proyecto Casa 99

Página web estática de la obra Casa 99: modelo 3D con instalaciones, etapas, cómputo, flujo de fondos, estructura, eléctrica, aberturas, planos, normativa y pendientes.

No tiene servidor ni base de datos. Es un `index.html` que lee archivos JSON que están al lado. Se publica con GitHub Pages desde la rama `main`, carpeta raíz.

El detalle de cada pestaña y del manejo del 3D está en [LEEME.md](LEEME.md).

## Ver la página en tu computadora

Con doble clic no anda, porque el navegador no deja leer los JSON. Abrí una terminal en la carpeta del repositorio y corré:

```
python3 -m http.server 8000
```

Después entrá a `http://localhost:8000`.

## Qué archivo cambiar según lo que quieras modificar

| Querés cambiar | Archivo |
|---|---|
| Un texto, una tabla, un precio o una fila de cualquier pestaña que no sea el 3D | `datos.json` (clave `pestanas`; las pestañas con precios van cifradas, ver el paso 1b). Los CSV de `datos/` son solo una copia para Excel: la página no los lee. |
| El aspecto, los colores, el visor 3D o los controles | `fuente/plantilla.html`, y después regenerar `index.html` (ver abajo). Para algo chico se puede tocar `index.html` directo, pero se pierde al regenerar. |
| Cómo se dibujan las pestañas (el código que lee `datos.json`) | `fuente/doc.js`, y después regenerar `index.html`. |
| El modelo 3D (muros, losas, instalaciones, detalle) | `edificio.json`, `instalaciones.json` y `detalle.json`. Salen del modelo del proyecto; no se editan a mano. |
| Cambios al modelo después del 15-12 (portón, medidores, revoques, techo B, planos V23…) | `fuente/cambios/*.json` (edificio) y `fuente/cambios_inst/*.json` (instalaciones). Las escribe `fuente/ifc_a_pagina.py` comparando dos IFC; se aplican con `fuente/construir.py` (ver paso 2). |
| Cosas que van solo en la página (puertas balcón semiabiertas, toldo y mesitas del local) | `fuente/tanda2_pagina.py` escribe `fuente/cambios/2026-12-17_tanda2_pagina.json`; las figuras salen de `fuente/geo.py`. No van al IFC ni al cómputo. |
| Los árboles del entorno | Cada árbol se elige y se oculta entero (tronco, ramas y copa). El número de árbol de cada triángulo lo agrega `fuente/arboles.py` a `edificio.json` (ver paso 2). |
| Los muebles de los deptos | `fuente/muebles.py` arma `muebles.json`: la cama, el sillón, la mesa, las sillas y las mesas de luz se arman ahí con cajas redondeadas; el resto son modelos de Poly Haven (CC0). Las ubicaciones están en el mismo archivo. |
| Una lámina de planos | `planos/` (imagen grande y su miniatura `t-...`). `planos/origen.json` dice de qué PDF salió cada juego. |
| Las fichas de aberturas | `aberturas/` |
| La memoria de cálculo estructural | `memoria.html` |

## Cómo regenerar la página

### 1. Los datos de las pestañas (`datos.json`, `datos/*.csv`, `planos/`)

Salen de las planillas Excel del proyecto, que **no están en este repositorio**. El script es `fuente/datos.py`.

Necesita Python 3 con `openpyxl`, y para los planos `pdftoppm` y `pdftotext` (poppler) y `convert` (ImageMagick).

```
pip install openpyxl
CASA99_PLANILLAS=/ruta/a/la/carpeta/del/proyecto python3 fuente/datos.py .
```

`CASA99_PLANILLAS` es la carpeta donde están las subcarpetas del proyecto (`casa99-computo-etapas/`, `casa99-flujo/`, `casa99-estructura/`, `casa99-instalaciones/`, `casa99-modelo/`). Si no se indica, usa `/mnt/project-files`. Las rutas exactas de cada planilla están arriba de todo del script, y de cada una toma siempre la versión más nueva.

### 1b. Las pestañas con precios van con contraseña

Etapas, Cómputo, Flujo de fondos y Eléctrica tienen precios. En `datos.json` van cifradas (AES-GCM, clave derivada de la contraseña con PBKDF2-SHA256) y la página las abre en el navegador cuando alguien pone la contraseña. El modelo 3D y las otras pestañas quedan abiertas. Los CSV con precios ya no se suben (están en `.gitignore`).

Después de correr `datos.py`, guardá el `datos.json` completo fuera del repositorio (por ejemplo como `datos_completo.json`) y cifralo así, con la contraseña en una variable de entorno:

```
pip install cryptography
C99_CLAVE='la contraseña' python3 fuente/cifrar_datos.py datos_completo.json datos.json
```

Nunca subas la contraseña, el `datos_completo.json` ni los CSV con precios. Es una protección simple para que no lo vea cualquiera: las versiones viejas del repositorio todavía tienen los datos sin cifrar.

### 2. El 3D y la página (`edificio.json`, `detalle.json`, `instalaciones.json`, `index.html`)

Todo se arma con un solo comando:

```
python3 fuente/construir.py
```

Hace, en este orden: `edificio.json` = `fuente/base/edificio_15-12-26.json` + las tandas de `fuente/cambios/*.json`; numera los árboles (`arboles.py`); saca ladrillos y juntas que quedan en los vanos de puerta y arma `detalle.json` desde su base (`vanos.py`); `instalaciones.json` = `fuente/base/instalaciones_15-12-26.json` + `fuente/cambios_inst/*.json`; y por último `index.html` con `armar.py`. Se puede correr más de una vez.

**Cuando cambia el IFC**, los cambios pasan a la página con `fuente/ifc_a_pagina.py`, que compara el IFC viejo con el nuevo pieza por pieza y escribe la tanda sola (qué sacar y qué agregar, con la categoría y el paso de obra aprendidos de la página actual):

```
pip install ifcopenshell
python3 -I fuente/ifc_a_pagina.py EDIFICIO_viejo.ifc EDIFICIO_nuevo.ifc edificio.json fuente/cambios/AAAA-MM-DD_que.json
python3 -I fuente/ifc_a_pagina.py INSTALACIONES_viejo.ifc INSTALACIONES_nuevo.ifc instalaciones.json fuente/cambios_inst/AAAA-MM-DD_que.json
python3 fuente/construir.py
```

Así se hizo la V23 (`2026-12-18_V23.json`). El muro del baño A1 corrido 2 cm va en `2026-12-18_V23b_muro_bano_A1.json` (y su par en `fuente/cambios_det/` para las juntas de la vista de detalle). Si una pieza movida es un ladrillo, la página la dibuja como copia de una caja: `ifc_a_pagina.py` lo anota en `mover_ladr` y `parche_modelo.py` mueve esas copias. Las tandas del 17-12 se escribieron a mano antes de tener esta herramienta; quedan como están.

`fuente/tanda2_pagina.py` arma lo que va solo en la página (puertas balcón del frente semiabiertas, toldo y mesitas del local): no va al IFC ni al cómputo.

Si llega un `edificio.json` nuevo armado entero desde el IFC, reemplazá el de `fuente/base/`, borrá las tandas que ya trae y corré `construir.py`.

### 3. Revisar y publicar

1. Abrí la página con el servidor local y mirá que carguen el 3D y todas las pestañas. Sin navegador, `fuente/captura/captura.js` saca capturas del 3D y cuenta triángulos y llamadas de dibujo (instrucciones al principio del archivo; `vistas_ejemplo.js` es un ejemplo de escena).
2. Hacé commit y push a `main`. GitHub Pages la vuelve a publicar sola en uno o dos minutos.

## Notas para quien la modifique

- Mantené las rutas relativas: la página se sirve desde una subcarpeta (`/Proyecto-Casa-99/`), así que no uses rutas que empiecen con `/`.
- `lib/three.min.js` es three.js 0.147 (licencia MIT), incluido para no depender de internet. No lo cambies de versión sin probar el 3D.
- Luz y color (desde el 18-12-26): colores en espacio lineal (`THREE.ColorManagement.legacyMode=false` al principio, salida sRGB). Toda textura de color nueva lleva `encoding=THREE.sRGBEncoding`; los mapas de relieve (`_n`) no. La vista real suma cielo, niebla lejana y tono fílmico (`realismo()`); la vista técnica queda con colores planos. Los colores y textos de interfaz (flechas de corte, resaltados) llevan `toneMapped:false`.
- Sombras del sol: en calidad normal y alta, fuera del recorrido a pie. El mapa de sombras se recalcula sólo cuando cambia lo que se ve (`sombraSucia()`, que llama `mueblesVis()`), no en cada cuadro. Con un corte, lo que queda del otro lado no hace sombra (`clipShadows` y `cortaSombras()`). En el celular (calidad liviana) no hay sombras ni muebles de entrada.
- El archivo `.nojekyll` hace que GitHub Pages publique los archivos tal cual. No lo borres.
- Ningún archivo pasa de 100 MB, que es el límite de GitHub por archivo. El más grande es `instalaciones.json` (5 MB).
- La página es pública: todo lo que se suba acá lo puede ver cualquiera que tenga el link.

## Versión

Modelo 3D y láminas de la pestaña Planos con los planos V23 del 18-12-26 (aspecto nuevo del 3D: cielo, sombras del sol y muebles nuevos); cómputo y demás datos del 17-12-26.
