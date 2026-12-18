#!/usr/bin/env python3
"""Aplica a edificio.json los cambios del modelo IFC que no pasan por el armado completo de la página.

Cada archivo de fuente/cambios/*.json lo escribe el script que cambió el IFC y tiene:
  quitar:  [{cat, caja: [x0, x1, y0, y1, z0, z1]}]   triángulos de esa categoría que caen enteros en la caja
           [{cat, centros: [[x, y, z]...]}]          o justo esos triángulos (centro de cada uno, en cm), los que escribe ifc_a_pagina.py
  agregar: [{cat, et, nombre, v: [[x, y, z]...], t: [[a, b, c]...]}]   mallas nuevas (coordenadas del modelo)
  mover_ladr: [{caja: [x0, x1, y0, y1, z0, z1], d: [dx, dy, dz]}]  traslada los ladrillos (copias de una caja, 'ladr')
           cuyo punto de inserción cae en la caja
Coordenadas del modelo: x del frente al fondo, y de costado, z para arriba (piso de PB = 0).

Uso: python3 fuente/parche_modelo.py fuente/base/edificio_15-12-26.json edificio.json fuente/cambios/*.json
Después correr fuente/arboles.py edificio.json y fuente/armar.py.
"""
import sys, json, base64, math, collections
import numpy as np

base, salida, cambios = sys.argv[1], sys.argv[2], sys.argv[3:]
D = json.load(open(base))

def a_pagina(v):          # modelo -> página
    v = np.asarray(v, float)
    return np.c_[v[:, 0] - 8.525, v[:, 2], 5.025 - v[:, 1]]
def a_modelo(p):
    return np.c_[p[:, 0] + 8.525, 5.025 - p[:, 2], p[:, 1]]
def nivel(zmax):
    return 0 if zmax <= 0.001 else min(5, max(1, math.floor((zmax - 0.01) / 2.8) + 1))
def leer(g):
    s = g.get('s', 1000)
    q = np.frombuffer(base64.b64decode(g['q']), np.int16).reshape(-1, 3) / s
    i = np.frombuffer(base64.b64decode(g['i']), np.uint32 if g.get('w') == 4 else np.uint16).reshape(-1, 3)
    return q, i
def escribir(g, q, i):
    s = g.get('s', 1000)
    g['q'] = base64.b64encode(np.round(q * s).astype(np.int16).tobytes()).decode()
    big = q.shape[0] > 65535
    g['i'] = base64.b64encode(i.astype(np.uint32 if big else np.uint16).tobytes()).decode()
    g['w'] = 4 if big else 2

n_q = collections.Counter(); n_a = collections.Counter(); n_m = collections.Counter()
for fn in cambios:
    C = json.load(open(fn))
    por_cat = collections.defaultdict(list); centros = collections.defaultdict(set)
    for q in C.get('quitar', []):
        if 'centros' in q: centros[q['cat']].update(map(tuple, q['centros']))
        else: por_cat[q['cat']].append(q['caja'])
    for g in D['grupos']:
        cajas = por_cat.get(g['cat']); cen = centros.get(g['cat'])
        if not (cajas or cen) or 'q' not in g: continue
        q, i = leer(g)
        mv = a_modelo(q)
        fuera = np.ones(len(i), bool)
        if cen:
            ct = np.round(mv[i].mean(1) * 100).astype(int)
            fuera &= ~np.array([tuple(c) in cen for c in ct.tolist()])
        for c in cajas or []:
            dentro_v = (mv[:, 0] >= c[0]) & (mv[:, 0] <= c[1]) & (mv[:, 1] >= c[2]) & (mv[:, 1] <= c[3]) & (mv[:, 2] >= c[4]) & (mv[:, 2] <= c[5])
            fuera &= ~dentro_v[i].all(1)
        if (~fuera).any():
            n_q[g['cat']] += int((~fuera).sum())
            i = i[fuera]
            usados = np.unique(i)
            mapa = -np.ones(len(q), np.int64); mapa[usados] = np.arange(len(usados))
            escribir(g, q[usados], mapa[i])
    D['grupos'] = [g for g in D['grupos'] if 'q' not in g or len(base64.b64decode(g['i'])) > 0]
    nuevos = collections.defaultdict(lambda: ([], []))
    for a in C.get('agregar', []):
        v = np.asarray(a['v'], float); t = np.asarray(a['t'], int)
        k = (a['cat'], a['et'], nivel(v[:, 2].max()))
        V, T = nuevos[k]
        off = sum(len(x) for x in V)
        V.append(v); T.append(t + off)
        n_a[a['cat']] += len(t)
    for (cat, et, niv), (V, T) in nuevos.items():
        v = a_pagina(np.vstack(V)); t = np.vstack(T)
        g = {'et': et, 'cat': cat, 'nivel': niv}
        escribir(g, v, t)
        D['grupos'].append(g)
    # cada ladrillo se mueve una sola vez por tanda (una junta y su ladrillo pueden pedir lo mismo)
    for g in D.get('ladr', []) if C.get('mover_ladr') else []:
        o = np.frombuffer(base64.b64decode(g['o']), np.int16).reshape(-1, 3).copy()
        mo = a_modelo(o / 1000.0); hecho = np.zeros(len(o), bool)
        for m in C['mover_ladr']:
            c = m['caja']; d = np.round(np.array([m['d'][0], m['d'][2], -m['d'][1]]) * 1000).astype(np.int16)   # a la página, en mm
            sel = ~hecho & (mo[:, 0] >= c[0]) & (mo[:, 0] <= c[1]) & (mo[:, 1] >= c[2]) & (mo[:, 1] <= c[3]) & (mo[:, 2] >= c[4]) & (mo[:, 2] <= c[5])
            o[sel] += d; hecho |= sel
        if hecho.any():
            g['o'] = base64.b64encode(o.tobytes()).decode(); n_m[g['cat']] += int(hecho.sum())
json.dump(D, open(salida, 'w'), separators=(',', ':'))
print('quitados:', dict(n_q))
print('agregados:', dict(n_a))
if n_m: print('ladrillos movidos:', dict(n_m))
