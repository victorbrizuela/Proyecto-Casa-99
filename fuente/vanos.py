#!/usr/bin/env python3
"""Saca de los muros dibujados ladrillo por ladrillo los ladrillos y las juntas que quedaron dentro de los vanos de las puertas.

Los muros de baños y cocinas se armaron ladrillo por ladrillo antes de abrir algunas puertas: el vano se cortó en el muro
y en el revoque, pero los ladrillos y las juntas de mortero siguieron ahí (se veían como palitos grises sueltos en la puerta).
Lo mismo con los trocitos de revoque de cantos que tapaban una puerta en los pisos 1 a 3 (rayitas blancas en la hoja)
y una astilla de mesada.
El vano de cada puerta sale de su hoja (categoría puerta_hoja de edificio.json): ancho y alto de la hoja, y 15 cm a cada lado
en el espesor del muro.

Uso: python3 fuente/vanos.py edificio.json fuente/base/detalle_15-12-26.json detalle.json
(edificio.json se corrige en el lugar; detalle.json se arma desde la base).
"""
import sys, json, base64, glob, os
import numpy as np

f_edif, f_det_base, f_det = sys.argv[1:4]
E = json.load(open(f_edif))
D = json.load(open(f_det_base))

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

# vanos: cajas de las hojas (coordenadas de la página), ensanchadas en el espesor del muro
vanos = []
for g in E['grupos']:
    if g['cat'] != 'puerta_hoja': continue
    q, i = leer(g)
    T = q[i]
    # cada hoja es una caja suelta: se separan por vértices compartidos
    par = list(range(len(T)))
    def raiz(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    vis = {}
    for t in range(len(i)):
        for k in i[t]:
            k = int(k)
            if k in vis: par[raiz(t)] = raiz(vis[k])
            else: vis[k] = t
    comp = {}
    for t in range(len(i)): comp.setdefault(raiz(t), []).append(t)
    for ts in comp.values():
        P = T[ts].reshape(-1, 3); mn, mx = P.min(0), P.max(0); d = mx - mn
        if d[1] < 1.5 or min(d[0], d[2]) > 0.12 or max(d[0], d[2]) < 0.4: continue
        fino = 0 if d[0] < d[2] else 2
        a, b = mn.copy(), mx.copy()
        a[fino] -= 0.15; b[fino] += 0.15
        a[1] += 0.02; b[1] -= 0.02
        vanos.append((a, b))

def adentro(c):
    m = np.zeros(len(c), bool)
    for a, b in vanos: m |= np.all((c > a) & (c < b), axis=1)
    return m

def limpiar_grupos(Dx, cats, rotulo):
    # se sacan los triángulos que caen enteros dentro de un vano (las juntas se cortan contra la jamba)
    n = 0
    for g in Dx['grupos']:
        if g['cat'] not in cats or 'q' not in g: continue
        q, i = leer(g)
        T = q[i]
        malo = np.zeros(len(i), bool)
        C = T.mean(1); chico = (T.max(1) - T.min(1)).max(1) < 0.25   # trocitos (juntas, cantos) que asoman un poco del vano
        for a, b in vanos:
            malo |= np.all((T > a - 1e-4) & (T < b + 1e-4), axis=(1, 2))
            malo |= chico & np.all((C > a) & (C < b), axis=1)
        if not malo.any(): continue
        n += int(malo.sum())
        i2 = i[~malo]; usados = np.unique(i2)
        mapa = -np.ones(len(q), np.int64); mapa[usados] = np.arange(len(usados))
        escribir(g, q[usados], mapa[i2])
    Dx['grupos'] = [g for g in Dx['grupos'] if 'q' not in g or len(base64.b64decode(g['i'])) > 0]
    print(f'{rotulo}: {n} triángulos de juntas sacados de los vanos')

def nuevo_grupo(Dx, g0, cat, q, i):
    usados = np.unique(i); mapa = -np.ones(len(q), np.int64); mapa[usados] = np.arange(len(usados))
    g = {k: g0[k] for k in ('et', 'nivel', 's') if k in g0}; g['cat'] = cat
    escribir(g, q[usados], mapa[i]); Dx['grupos'].append(g)

def hormigon_visto(Dx):
    """Vigas y columnas son de hormigón visto sin pulir (Victor 17/12/26). En la página:
    - los trocitos de revoque que quedaron pegados sobre caras de vigas y columnas pasan a verse como la viga;
    - las falsas vigas de las cocinas (cielo_sus angosto) se ven como las vigas de verdad."""
    S = []
    for g in Dx['grupos']:
        if g['cat'] in ('viga', 'col', 'vborde') and 'q' in g:
            q, i = leer(g); S.append(q[i])
    S = np.concatenate(S)
    def nrm(T):
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1)
        return n / (a[:, None] + 1e-12), a / 2
    ns, _ = nrm(S); ds = (ns * S[:, 0]).sum(1); lo = S.min(1) - 0.035; hi = S.max(1) + 0.035
    nuevos = []; m2 = 0.0
    for g in Dx['grupos']:
        if g['cat'] not in ('revoque', 'muro_ex') or 'q' not in g: continue
        q, i = leer(g); T = q[i]; nt, ar = nrm(T); C = T.mean(1); ok = np.zeros(len(T), bool)
        for a in range(0, len(T), 3000):
            t = T[a:a + 3000]; c = C[a:a + 3000]
            par = np.abs(nt[a:a + 3000] @ ns.T) > 0.98
            dist = np.abs(c @ ns.T - ds[None]) < 0.04
            caja = np.all((t.min(1)[:, None] > lo[None]) & (t.max(1)[:, None] < hi[None]), axis=2)
            ok[a:a + 3000] = (par & dist & caja).any(1)
        if not ok.any(): continue
        m2 += float(ar[ok].sum())
        nuevos.append((g, q, i[ok]))
        i2 = i[~ok]; usados = np.unique(i2); mapa = -np.ones(len(q), np.int64); mapa[usados] = np.arange(len(usados))
        escribir(g, q[usados], mapa[i2])
    for g, q, i in nuevos: nuevo_grupo(Dx, g, 'viga', q, i)
    nf = 0
    for g in list(Dx['grupos']):
        if g['cat'] != 'cielo_sus' or 'q' not in g: continue
        q, i = leer(g); T = q[i]
        par = list(range(len(i)))
        def raiz(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        vis = {}
        for t in range(len(i)):
            for k in i[t]:
                k = int(k)
                if k in vis: par[raiz(t)] = raiz(vis[k])
                else: vis[k] = t
        comp = {}
        for t in range(len(i)): comp.setdefault(raiz(t), []).append(t)
        angosto = np.zeros(len(i), bool)
        for ts in comp.values():
            P = T[ts].reshape(-1, 3); d = P.max(0) - P.min(0)
            if min(d[0], d[2]) < 0.45 and max(d[0], d[2]) > 1.0 and d[1] > 0.12: angosto[ts] = True; nf += 1
        if not angosto.any(): continue
        nuevo_grupo(Dx, g, 'viga', q, i[angosto])
        i2 = i[~angosto]; usados = np.unique(i2); mapa = -np.ones(len(q), np.int64); mapa[usados] = np.arange(len(usados))
        escribir(g, q[usados], mapa[i2])
    Dx['grupos'] = [g for g in Dx['grupos'] if 'q' not in g or len(base64.b64decode(g['i'])) > 0]
    print(f'hormigón visto: {m2:.1f} m2 de revoque sobre vigas y columnas y {nf} piezas de falsa viga se ven como hormigón')

def limpiar_ladr(Dx, rotulo):
    n = 0
    for g in Dx.get('ladr', []):
        o = np.frombuffer(base64.b64decode(g['o']), np.int16).reshape(-1, 3)
        s = np.frombuffer(base64.b64decode(g['s']), np.uint16)
        e = np.frombuffer(base64.b64decode(g['e']), np.uint16).reshape(-1, 3)
        m = ~adentro(o / 1000 + e / 1000 * np.array([0.5, 0.5, -0.5]))   # o es la esquina de la caja de forma 0..1, 0..1, -1..0
        if m.all(): continue
        n += int((~m).sum())
        g['o'] = base64.b64encode(o[m].tobytes()).decode()
        g['s'] = base64.b64encode(s[m].tobytes()).decode()
        g['e'] = base64.b64encode(e[m].tobytes()).decode()
    print(f'{rotulo}: {n} ladrillos sacados de los vanos')

# vanos que quedaron libres porque se sacó la puerta (cambios con 'vanos_libres', cajas en coordenadas del modelo)
for fn in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cambios', '*.json'))):
    for c in json.load(open(fn)).get('vanos_libres', []):
        x0, x1, y0, y1, z0, z1 = c
        a, b = np.array([x0 - 8.525, z0, 5.025 - y1]), np.array([x1 - 8.525, z1, 5.025 - y0])
        fino = 0 if (x1 - x0) < (y1 - y0) else 2
        a[fino] -= 0.15; b[fino] += 0.15; a[1] += 0.02; b[1] -= 0.02
        vanos.append((a, b))
print(len(vanos), 'vanos de puerta')
limpiar_ladr(E, 'edificio.json')
limpiar_grupos(E, ('mortero', 'ladrillo', 'ladrillo_picar', 'revoque', 'mesada'), 'edificio.json')
limpiar_ladr(D, 'detalle.json')
limpiar_grupos(D, ('mortero',), 'detalle.json')
hormigon_visto(E)
json.dump(E, open(f_edif, 'w'), separators=(',', ':'))
json.dump(D, open(f_det, 'w'), separators=(',', ':'))
