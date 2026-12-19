# Proyecto Casa 99

Es una página web común, sin servidor propio ni cuenta de nada: un `index.html` con sus archivos al lado. La podés copiar, mover, subir a cualquier hosting o abrirla y cambiarla con cualquier editor o con cualquier otra IA.

## Qué tiene

Diez pestañas:

1. **3D**: el modelo del edificio con las instalaciones. En la vista real tiene cielo, sombras del sol y muebles (en el celular arranca en calidad liviana, sin sombras ni muebles, para que ande fluido).
2. **Etapas**: las 7 etapas, con el costo de cada una y el costo por rubro.
3. **Cómputo**: una sola lista larga, agrupada por rubro, con los precios de cada insumo.
4. **Flujo**: el flujo de fondos por las 7 etapas y cuándo termina cada una con un aporte fijo.
5. **Estructura**: la planilla de armaduras y la memoria de cálculo.
6. **Eléctrica**: los materiales de la etapa 1, la potencia y los planos.
7. **Aberturas**: las fichas.
8. **Planos**: vista previa de todas las láminas del juego vigente (V23 unificada, 19-12-26).
9. **Normativa**: el control contra el código de Posadas.
10. **Pendientes**: lo que falta decidir y lo ya decidido.

La pestaña de listas de compra por etapa se sacó el 17-12-26: manda la lista única del cómputo.

### Cómo se maneja el 3D

- **Girar**: arrastrá con un dedo o con el botón izquierdo. Gira alrededor del punto que tocaste, que se marca con una bolita naranja.
- **Mover**: arrastrá con dos dedos, con el botón derecho o con Shift.
- **Acercar**: pellizcá o usá la rueda. Acerca hacia donde está el dedo o el cursor.
- **Seleccionar**: tocá un elemento. Con Ctrl o Shift sumás más de uno.
- **Ocultar lo seleccionado**: tecla **H** (o Supr), o el botón "Ocultar" que aparece al seleccionar. Los árboles se ocultan enteros, con copa y tronco.
- **Ver solo lo seleccionado**: tecla **I**, o el botón "Aislar".
- **Volver a mostrar todo**: tecla **M**, o el botón "Mostrar todo".
- **Encuadrar lo seleccionado**: tecla **F**, o tocá dos veces el elemento.
- **Soltar la selección**: Esc.
- El panel de opciones prende y apaga capas, cambia la etapa de obra y hace cortes.
- **Corte:** elegís horizontal, frente-fondo, de costado o caja de corte, y arrastrás las flechas azules (o la barra). "Ver el otro lado" invierte qué mitad se ve.
- **Recorrer a pie:** camina a 1,60 m de altura, choca con muros y barandas y sube escaleras. En la compu: flechas o W A S D, arrastrar para mirar, Shift corre, Esc sale. En el celular: el círculo de abajo para caminar y el dedo para mirar.

## Cómo abrirla en tu computadora

Si abrís el `index.html` con doble clic, el navegador no lo deja leer los archivos de datos y la página avisa que falta un servidor. Hay que abrir la carpeta con un servidor local, que es un solo comando:

1. Abrí una terminal en esta carpeta.
2. Escribí `python3 -m http.server 8000`. En Windows puede ser `py -m http.server 8000`.
3. En el navegador, entrá a `http://localhost:8000`.

Cualquier otro servidor estático sirve igual, por ejemplo la extensión Live Server de VS Code o `npx serve`.

## Cómo publicarla

Subí la carpeta entera, tal cual, a cualquier hosting de páginas estáticas: Netlify (se arrastra la carpeta), GitHub Pages, Cloudflare Pages, Vercel o el hosting que tengas. No necesita base de datos ni nada que se ejecute en el servidor.

Ojo: la página tiene costos, nombres y datos de la obra. Si la publicás en una dirección abierta, la puede ver cualquiera que tenga el link.

## Qué es cada archivo

| Archivo o carpeta | Qué es |
|---|---|
| `index.html` | La página: el estilo, el 3D y el código que arma las pestañas. |
| `datos.json` | Todo el contenido de las pestañas 2 a 10 (tablas, textos, listas). Las pestañas con precios (Etapas, Cómputo, Flujo, Eléctrica) van cifradas y se abren con contraseña; ver `fuente/cifrar_datos.py`. |
| `datos/*.csv` | Las tablas sin precios en CSV (separadas por punto y coma, para abrir en Excel). Los CSV con precios ya no se publican. |
| `memoria.html` | La memoria de cálculo estructural, que se abre desde la pestaña Estructura. |
| `edificio.json`, `instalaciones.json`, `detalle.json` | El modelo 3D (geometría comprimida por grupo). |
| `planos/` | Una imagen por lámina y su miniatura (`t-...`). `origen.json` dice de qué PDF salió cada juego. |
| `aberturas/` | Las fichas de las aberturas. |
| `lib/three.min.js` | three.js 0.147, la librería del 3D (licencia MIT en `lib/three-LICENSE.txt`). Está incluida para que la página no dependa de internet. |
| `fuente/` | Los scripts que arman la página y los datos (ver abajo). |

## Cómo se actualiza

Los datos no se escriben a mano: salen de las planillas del proyecto con dos scripts de Python que están en `fuente/`.

- `fuente/planos.py` arma la pestaña Planos y sus imágenes desde una copia de la carpeta PDF del Drive (un solo juego con nombre simple: "CASA 99 - JUEGO COMPLETO n de m.pdf", "CASA 99 - SANITARIAS n de m.pdf" y "CASA 99 - MUNICIPAL ETAPA 1.pdf"). Se puede correr solo, sin la contraseña: `python3 -I fuente/planos.py CARPETA_PDF`. `datos.py` usa la misma función.
- `fuente/construir.py` arma el 3D de una vez (edificio, detalle, instalaciones e `index.html`) aplicando las tandas de `fuente/cambios*/` en orden. Para pasar un IFC nuevo: `fuente/ifc_a_pagina.py IFC_VIEJO IFC_NUEVO PAGINA.json TANDA.json` y después `construir.py`. Regla: una tanda por versión del IFC, comparada contra la versión anterior; si una versión se reemplaza, se borra su tanda en vez de apilar otra encima.
- `fuente/datos.py` lee las planillas y escribe `datos.json`, los CSV y las imágenes de `planos/`. Uso: `python3 fuente/datos.py CARPETA_DE_LA_PAGINA`. Necesita `openpyxl` y, para los planos, `pdftoppm`, `pdftotext` (poppler) y `convert` (ImageMagick). Las rutas de las planillas están arriba de todo del script; hoy apuntan a la carpeta del proyecto (`/mnt/project-files/...`) y hay que cambiarlas si las planillas están en otro lado. Siempre toma la versión más nueva de cada planilla.
- `fuente/tanda2_pagina.py` (con `fuente/geo.py`) arma lo que es solo de la página: las 9 puertas balcón del frente redibujadas según la ficha DISEÑO 1 con algunas hojas abiertas hacia adentro, el toldo rebatible del local y 2 mesitas con sillas (ambientación, en el grupo Entorno).
- `fuente/parche_modelo.py` aplica a `edificio.json` los cambios del IFC posteriores al 15-12 (`fuente/cambios/*.json`: qué sacar por caja y categoría, y las mallas nuevas con su etapa) sobre `fuente/base/edificio_15-12-26.json`.
- `fuente/arboles.py` numera los árboles del entorno en `edificio.json` (cada triángulo de tronco, copa o palmera lleva su número de árbol), así en el 3D cada árbol se elige y se oculta entero. Correrlo cada vez que se reemplaza `edificio.json`: `python3 fuente/arboles.py edificio.json`.
- `fuente/armar.py` arma el `index.html` a partir de `fuente/plantilla.html` (estilo y 3D) y `fuente/doc.js` (las pestañas), y le copia del visor 3D anterior los datos de categorías, niveles y etapas. Uso: `python3 fuente/armar.py fuente/visor_3d_anterior.html index.html`.

Para cambiar algo chico (un texto, un color) también se puede editar directamente `index.html` o `datos.json`.

## De dónde salen los datos (17-12-26)

- Cómputo y flujo: "CASA 99 - COMPUTO.xlsx" del 17-12-26.
- Estructura: la planilla de armaduras y la memoria de cálculo del 17-12-26.
- Eléctrica: los materiales de la etapa 1 y la vista previa de IE-01, IE-02 y el unifilar del 15-12-26.
- Planos: el juego único del 19-12-26 (V23 unificada con los cambios de la otra IA): juego completo en 5 PDF, sanitarias en 3 y municipal etapa 1 (`planos.py` los une). La carátula municipal M-00 no se publica porque tiene la dirección del lote.
- 3D (19-12-26): IFC de edificio e instalaciones V23 unificados. Tanda `2026-12-19_V23_unificada` en `fuente/cambios` y `fuente/cambios_inst`, contra los IFC V23 del 18-12; reemplaza las tres tandas sueltas de la otra IA de esa mañana (baño A1, lavatorio A1, cocina A1), que se sacaron.
- Pestañas cifradas (Etapas, Cómputo, Flujo, Eléctrica): quedaron con el cómputo de las 14:34 del 19-12 ($246,60 M). El cómputo unificado da $246,61 M; para pasarlo hace falta volver a cifrar con la contraseña (`fuente/cifrar_datos.py`).
- Las compras a adelantar y la decisión de comprar o alquilar equipos todavía vienen del flujo del 14-12-26.

Los precios marcados FALTANTE suman $0, así que los totales reales van a ser más altos.

