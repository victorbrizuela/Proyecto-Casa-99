#!/usr/bin/env python3
"""Numera los árboles del entorno en edificio.json, para que en el 3D cada árbol se seleccione
y se oculte entero (tronco, ramas, copa y hojas de palmera) con un solo toque.

Uso: python3 fuente/arboles.py edificio.json

Agrega a los grupos ent_tronco, ent_copa y ent_palma una lista 'arb' (base64, uint16 por
triángulo) con el número de árbol de cada triángulo. El mismo número en los tres grupos es
el mismo árbol. La página la lee en fuente/plantilla.html (función partes).
Correrlo cada vez que se reemplace edificio.json con un modelo nuevo. Se puede correr dos
veces: vuelve a calcular todo. Necesita solo numpy.

Cómo arma cada árbol:
1. Separa cada grupo en piezas sueltas (triángulos que comparten vértices).
2. Cada pieza de tronco que arranca del suelo (menos de 0,3 m) es un árbol nuevo.
3. Las ramas se cuelgan, de abajo hacia arriba, del árbol de la pieza de tronco más cercana.
4. Cada hoja de la copa y de las palmeras va al árbol cuyo tronco o rama le queda más cerca.
"""
import sys, json, base64
import numpy as np

ARB = ('ent_tronco', 'ent_copa', 'ent_palma')
BASE = 0.3      # m: una pieza de tronco que baja de esto arranca del suelo
LEJOS = 8.0     # m: una pieza más lejos que esto de todo árbol queda como árbol propio


def dec(g):
    v = np.frombuffer(base64.b64decode(g['q']), '<i2').reshape(-1, 3) / g.get('s', 1000)
    t = np.frombuffer(base64.b64decode(g['i']), '<u2' if g['w'] == 2 else '<u4').astype(np.int64).reshape(-1, 3)
    return v, t


def piezas(n, t):
    par = np.arange(n)
    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in t:
        ra = f(a); par[f(b)] = ra; par[f(c)] = ra
    raiz = np.array([f(x) for x in range(n)])
    _, lab = np.unique(raiz[t[:, 0]], return_inverse=True)
    return lab.reshape(-1)


def cercano(pts, ref):
    """Para cada punto de pts, índice del punto de ref más cercano y su distancia."""
    idx = np.empty(len(pts), np.int64); dist = np.empty(len(pts))
    for k in range(0, len(pts), 512):
        d2 = ((pts[k:k + 512, None, :] - ref[None, :, :]) ** 2).sum(-1)
        idx[k:k + 512] = d2.argmin(1); dist[k:k + 512] = np.sqrt(d2.min(1))
    return idx, dist


def main(ruta):
    d = json.load(open(ruta, encoding='utf-8'))
    G = {g['cat']: g for g in d['grupos'] if g['cat'] in ARB}
    if 'ent_tronco' not in G:
        print('no hay árboles del entorno'); return
    info = {}
    for c, g in G.items():
        v, t = dec(g); lab = piezas(len(v), t)
        info[c] = (v, t, lab, lab.max() + 1 if len(lab) else 0)

    # 2 y 3: troncos y ramas
    v, t, lab, n = info['ent_tronco']
    pie = [np.unique(t[lab == k].ravel()) for k in range(n)]
    ymin = np.array([v[p, 1].min() for p in pie])
    arb_pieza = np.full(n, -1)
    nuevo = 0
    for k in np.argsort(ymin):
        if ymin[k] < BASE:
            arb_pieza[k] = nuevo; nuevo += 1; continue
        hechos = [j for j in range(n) if arb_pieza[j] >= 0]
        ref = np.concatenate([v[pie[j]] for j in hechos]); dueno = np.concatenate([np.full(len(pie[j]), arb_pieza[j]) for j in hechos])
        i, dist = cercano(v[pie[k]], ref)
        m = dist.argmin()
        if dist[m] <= LEJOS: arb_pieza[k] = dueno[i[m]]
        else: arb_pieza[k] = nuevo; nuevo += 1
    tri_arb = {'ent_tronco': arb_pieza[lab]}
    esq = v[np.concatenate(pie)]; esq_arb = np.concatenate([np.full(len(p), arb_pieza[k]) for k, p in enumerate(pie)])

    # 4: hojas de copas y palmeras
    for c in ('ent_copa', 'ent_palma'):
        if c not in info: continue
        vc, tc, labc, nc = info[c]
        cen = np.array([vc[np.unique(tc[labc == k].ravel())].mean(0) for k in range(nc)])
        i, dist = cercano(cen, esq)
        a = esq_arb[i].copy()
        for k in np.where(dist > LEJOS)[0]:
            a[k] = nuevo; nuevo += 1
        tri_arb[c] = a[labc]

    for c, a in tri_arb.items():
        G[c]['arb'] = base64.b64encode(a.astype('<u2').tobytes()).decode()
    json.dump(d, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    tam = np.bincount(np.concatenate(list(tri_arb.values())), minlength=nuevo)
    print('árboles', nuevo, '· triángulos por árbol: mín', tam.min(), 'máx', tam.max())


if __name__ == '__main__':
    main(sys.argv[1])
