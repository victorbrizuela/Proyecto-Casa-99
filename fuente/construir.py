#!/usr/bin/env python3
"""Arma de una vez el 3D de la página: edificio.json, detalle.json, instalaciones.json e index.html.

Uso (desde la carpeta de la página): python3 fuente/construir.py

Orden:
 1. edificio.json = fuente/base/edificio_15-12-26.json + fuente/cambios/*.json (en orden de nombre)
 2. numera los árboles del entorno (cada árbol se elige entero)
 3. saca ladrillos y juntas que quedan dentro de los vanos de puerta; arma detalle.json desde su base
 4. detalle.json += fuente/cambios_det/*.json, si hay
 5. instalaciones.json = fuente/base/instalaciones_15-12-26.json + fuente/cambios_inst/*.json
 6. index.html = fuente/plantilla.html + fuente/doc.js (fuente/armar.py)

Para pasar a la página un IFC nuevo: fuente/ifc_a_pagina.py escribe la tanda en fuente/cambios (y cambios_inst),
y después se corre este script. No hace falta tocar los JSON a mano.
"""
import glob, os, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'fuente')
py = [sys.executable, '-I']


def correr(*a):
    print('>', ' '.join(os.path.relpath(x, R) if os.path.isabs(x) else x for x in a[2:]))
    subprocess.run(list(a), check=True, cwd=R)


def tandas(carpeta):
    return sorted(glob.glob(os.path.join(F, carpeta, '*.json')))


correr(*py, os.path.join(F, 'parche_modelo.py'), os.path.join(F, 'base', 'edificio_15-12-26.json'), os.path.join(R, 'edificio.json'), *tandas('cambios'))
correr(*py, os.path.join(F, 'arboles.py'), os.path.join(R, 'edificio.json'))
correr(*py, os.path.join(F, 'vanos.py'), os.path.join(R, 'edificio.json'), os.path.join(F, 'base', 'detalle_15-12-26.json'), os.path.join(R, 'detalle.json'))
if tandas('cambios_det'):
    correr(*py, os.path.join(F, 'parche_modelo.py'), os.path.join(R, 'detalle.json'), os.path.join(R, 'detalle.json'), *tandas('cambios_det'))
correr(*py, os.path.join(F, 'parche_modelo.py'), os.path.join(F, 'base', 'instalaciones_15-12-26.json'), os.path.join(R, 'instalaciones.json'), *tandas('cambios_inst'))
correr(*py, os.path.join(F, 'armar.py'), os.path.join(F, 'visor_3d_anterior.html'), os.path.join(R, 'index.html'))
print('listo')
