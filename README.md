# Proyecto Casa 99

Página web estática de la obra Casa 99: modelo 3D con instalaciones, etapas, cómputo, compras, flujo de fondos, estructura, eléctrica, aberturas, planos, normativa y pendientes.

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
| Cambios al modelo después del 15-12 (portón, medidores, revoques, techo B…) | `fuente/cambios/*.json` (edificio) y `fuente/cambios_inst/*.json` (instalaciones), aplicados con `fuente/parche_modelo.py` (ver paso 2). |
| Cosas que van solo en la página (puertas balcón semiabiertas, toldo y mesitas del local) | `fuente/tanda2_pagina.py` escribe `fuente/cambios/2026-12-17_tanda2_pagina.json`; las figuras salen de `fuente/geo.py`. No van al IFC ni al cómputo. |
| Los árboles del entorno | Cada árbol se elige y se oculta entero (tronco, ramas y copa). El número de árbol de cada triángulo lo agrega `fuente/arboles.py` a `edificio.json` (ver paso 2). |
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

Etapas, Cómputo, Compras, Flujo de fondos y Eléctrica tienen precios. En `datos.json` van cifradas (AES-GCM, clave derivada de la contraseña con PBKDF2-SHA256) y la página las abre en el navegador cuando alguien pone la contraseña. El modelo 3D y las otras pestañas quedan abiertas. Los CSV con precios ya no se suben (están en `.gitignore`).

Después de correr `datos.py`, guardá el `datos.json` completo fuera del repositorio (por ejemplo como `datos_completo.json`) y cifralo así, con la contraseña en una variable de entorno:

```
pip install cryptography
C99_CLAVE='la contraseña' python3 fuente/cifrar_datos.py datos_completo.json datos.json
```

Nunca subas la contraseña, el `datos_completo.json` ni los CSV con precios. Es una protección simple para que no lo vea cualquiera: las versiones viejas del repositorio todavía tienen los datos sin cifrar.

### 2. La página (`index.html`)

`edificio.json` se arma desde el modelo del 15-12-26 (`fuente/base/edificio_15-12-26.json`) más los cambios que se le hicieron después al IFC (`fuente/cambios/*.json`, uno por tanda, los escribe el script que cambió el IFC). Después se numeran los árboles (si no, cada rama se elige por separado):

```
python3 fuente/parche_modelo.py fuente/base/edificio_15-12-26.json edificio.json fuente/cambios/*.json
python3 fuente/arboles.py edificio.json
python3 -I fuente/vanos.py edificio.json fuente/base/detalle_15-12-26.json detalle.json
```

`vanos.py` saca de los vanos de puerta los ladrillos y las juntas de mortero que quedaban flotando (en `edificio.json` y en `detalle.json`, que se arma desde `fuente/base/detalle_15-12-26.json`). En el IFC lo mismo lo hizo `c99_juntas_vanos_1712.py`. La tanda 4 (`2026-12-17_tanda4_borde_losa.json`) es el revoque del borde de las losas rehecho por `c99_borde_losa_1712.py`, para que no cruce los patios.

`instalaciones.json` se arma igual, desde `fuente/base/instalaciones_15-12-26.json` más `fuente/cambios_inst/*.json` (la bajada pluvial de la cochera llevada a la medianera y los termotanques redondeados):

```
python3 fuente/parche_modelo.py fuente/base/instalaciones_15-12-26.json instalaciones.json fuente/cambios_inst/*.json
```

Si llega un `edificio.json` nuevo armado entero desde el IFC, reemplazá el de `fuente/base/`, borrá los cambios que ya trae y corré los dos pasos igual.

Se puede correr más de una vez sin problema. Después armá la página:

```
python3 fuente/armar.py fuente/visor_3d_anterior.html index.html
```

Junta `fuente/plantilla.html` (estilo y 3D) con `fuente/doc.js` (pestañas) y copia del visor anterior las categorías, niveles y etapas de obra del 3D.

### 3. Revisar y publicar

1. Abrí la página con el servidor local y mirá que carguen el 3D y todas las pestañas.
2. Hacé commit y push a `main`. GitHub Pages la vuelve a publicar sola en uno o dos minutos.

## Notas para quien la modifique

- Mantené las rutas relativas: la página se sirve desde una subcarpeta (`/Proyecto-Casa-99/`), así que no uses rutas que empiecen con `/`.
- `lib/three.min.js` es three.js 0.147 (licencia MIT), incluido para no depender de internet. No lo cambies de versión sin probar el 3D.
- El archivo `.nojekyll` hace que GitHub Pages publique los archivos tal cual. No lo borres.
- Ningún archivo pasa de 100 MB, que es el límite de GitHub por archivo. El más grande es `instalaciones.json` (5 MB).
- La página es pública: todo lo que se suba acá lo puede ver cualquiera que tenga el link.

## Versión

Modelo y datos del 15-12-26.
