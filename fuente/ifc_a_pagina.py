#!/usr/bin/env python3
"""Pasa a la página los cambios entre dos versiones de un IFC de Casa 99.

Compara el IFC viejo con el nuevo elemento por elemento (por GlobalId) y escribe una tanda de cambios
para fuente/parche_modelo.py: saca de la página lo que se quitó o cambió y agrega la malla nueva, sacada
del IFC nuevo con los vanos ya cortados. La categoría (color y capa del visor) y el paso de obra de cada
pieza se aprenden de la página actual: se buscan sus triángulos en el JSON y se copian los de esa pieza,
o, si es nueva, los de la pieza del IFC viejo con el nombre más parecido y los del paso de obra más cercano.

Uso:
  python3 -I fuente/ifc_a_pagina.py VIEJO.ifc NUEVO.ifc PAGINA.json SALIDA.json [--cat-defecto revoque]
Ejemplo (edificio, instalaciones y detalle salen de dos IFC, el de edificio y el de instalaciones):
  python3 -I fuente/ifc_a_pagina.py edificio_V18.ifc edificio_V23.ifc edificio.json fuente/cambios/2026-12-18_V23.json
  python3 -I fuente/ifc_a_pagina.py edificio_V18.ifc edificio_V23.ifc detalle.json fuente/cambios_det/2026-12-18_V23.json
  python3 -I fuente/ifc_a_pagina.py instal_V18.ifc instal_V23.ifc instalaciones.json fuente/cambios_inst/2026-12-18_V23.json
Después: python3 fuente/construir.py
Necesita ifcopenshell (pip install ifcopenshell).
"""
import sys, json, base64, difflib, re, collections
import numpy as np
import ifcopenshell, ifcopenshell.geom
import ifcopenshell.util.placement as up

viejo, nuevo, pagina, salida = sys.argv[1:5]
CAT_DEF = sys.argv[sys.argv.index('--cat-defecto') + 1] if '--cat-defecto' in sys.argv else None
FV, FN = ifcopenshell.open(viejo), ifcopenshell.open(nuevo)
ST = ifcopenshell.geom.settings(); ST.set('use-world-coords', True)
SALTEAR = ('IfcOpeningElement', 'IfcSpatialElement', 'IfcSpatialStructureElement', 'IfcSpace', 'IfcSite', 'IfcBuilding', 'IfcBuildingStorey')


# ---------- página: centroides de cada triángulo, en coordenadas del modelo ----------
P = json.load(open(pagina))
def leer(g):
    s = g.get('s', 1000)
    q = np.frombuffer(base64.b64decode(g['q']), np.int16).reshape(-1, 3) / s
    i = np.frombuffer(base64.b64decode(g['i']), np.uint32 if g.get('w') == 4 else np.uint16).reshape(-1, 3)
    return q, i
def a_modelo(p):
    return np.c_[p[:, 0] + 8.525, 5.025 - p[:, 2], p[:, 1]]
CEN = {}           # centroide redondeado a 1 cm -> índice de grupo
GC = []            # (cat, et, centroides) por grupo
for gi, g in enumerate(P['grupos']):
    if 'q' not in g: continue
    q, i = leer(g)
    c = a_modelo(q)[i].mean(1)
    GC.append((g['cat'], g['et'], c))
    for k in map(tuple, np.round(c * 100).astype(int)):
        CEN.setdefault(k, gi)


def malla(e):
    try:
        sh = ifcopenshell.geom.create_shape(ST, e)
    except Exception:
        return None
    v = np.array(sh.geometry.verts, float).reshape(-1, 3); t = np.array(sh.geometry.faces, int).reshape(-1, 3)
    return (v, t) if len(t) else None


VEC = [(a, b, c) for a in (0, -1, 1) for b in (0, -1, 1) for c in (0, -1, 1)]
HALL = {}


def votos(m, guid=None):
    """(cat, et) de la página que corresponde a una malla del IFC, por coincidencia de triángulos.
    Guarda en HALL[guid] los centros (en cm, tal como los redondea la página) de los triángulos encontrados."""
    v, t = m; c = v[t].mean(1)
    cnt = collections.Counter(); hall = collections.defaultdict(set)
    for k in map(tuple, np.round(c * 100).astype(int)):
        for d in VEC:
            kk = (k[0] + d[0], k[1] + d[1], k[2] + d[2]); gi = CEN.get(kk)
            if gi is not None:
                ce = (P['grupos'][gi]['cat'], P['grupos'][gi]['et']); cnt[ce] += 1; hall[ce[0]].add(kk); break
    if not cnt: return None
    (ce, n), = cnt.most_common(1)
    if n < max(2, 0.2 * len(t)): return None
    if guid: HALL[guid] = hall[ce[0]]
    return ce


def geo_firma(e):
    """Medidas de los sólidos extruidos de la pieza: detecta cambios de geometría que no mueven la ubicación
    (por ejemplo un cerámico que se estira)."""
    out = []
    for r in (e.Representation.Representations if e.Representation else []):
        for it in r.Items:
            if it.is_a('IfcExtrudedAreaSolid'):
                a = it.SweptArea; pp = getattr(a, 'Position', None)
                out.append((round(it.Depth, 4), tuple(np.round(it.Position.Location.Coordinates, 4)) if it.Position else None, a.is_a(),
                            round(getattr(a, 'XDim', 0) or 0, 4), round(getattr(a, 'YDim', 0) or 0, 4),
                            tuple(np.round(pp.Location.Coordinates, 4)) if pp is not None else None))
    return tuple(out)


def firma(e):
    M = np.round(up.get_local_placement(e.ObjectPlacement), 4) if e.ObjectPlacement else None
    ops = sorted((r.RelatedOpeningElement.GlobalId, tuple(np.round(up.get_local_placement(r.RelatedOpeningElement.ObjectPlacement), 4).ravel()))
                 for r in getattr(e, 'HasOpenings', []) or [])
    return (e.Name, None if M is None else tuple(M.ravel()), tuple(ops), geo_firma(e))


def productos(f):
    return {e.GlobalId: e for e in f.by_type('IfcProduct') if not any(e.is_a(x) for x in SALTEAR) and e.Representation}


PV, PN = productos(FV), productos(FN)
quitados = [PV[g] for g in PV if g not in PN]
agregados = [PN[g] for g in PN if g not in PV]
cambiados = [g for g in PV if g in PN and firma(PV[g]) != firma(PN[g])]
print('quitados %d, agregados %d, con cambios %d' % (len(quitados), len(agregados), len(cambiados)))

OUT = {'origen': 'fuente/ifc_a_pagina.py %s -> %s' % (viejo.split('/')[-1], nuevo.split('/')[-1]), 'quitar': [], 'agregar': [], 'mover_ladr': []}
APR = {}          # GlobalId viejo -> (cat, et)


def caja(v, m=0.003):
    a, b = v.min(0) - m, v.max(0) + m
    return [float(a[0]), float(b[0]), float(a[1]), float(b[1]), float(a[2]), float(b[2])]


def quitar(e):
    m = malla(e)
    if m is None: return None
    ce = votos(m, e.GlobalId)
    if ce is None: return None
    APR[e.GlobalId] = ce
    OUT['quitar'].append({'cat': ce[0], 'centros': [[int(a) for a in x] for x in sorted(HALL[e.GlobalId])], 'nombre': e.Name})
    return ce


def componentes(m):
    """Vértices de cada sólido suelto de una malla (triángulos unidos por vértices compartidos)."""
    v, t = m; par = list(range(len(v)))
    def r(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    key = {}
    for k, p in enumerate(map(tuple, np.round(v, 4))):
        if p in key: par[r(k)] = r(key[p])
        else: key[p] = k
    for a, b, c in t: par[r(b)] = r(a); par[r(c)] = r(a)
    grupos = collections.defaultdict(list)
    for k in range(len(v)): grupos[r(k)].append(k)
    return [v[ix] for ix in grupos.values()]


def agregar(e, ce):
    m = malla(e)
    if m is None: return
    v, t = m
    OUT['agregar'].append({'cat': ce[0], 'et': int(ce[1]), 'nombre': e.Name, 'v': np.round(v, 4).tolist(), 't': t.tolist()})


def limpio(n):
    return re.sub(r'\b(PLANTA BAJA|[123]º PISO|AZOTEA|P\d+|V\d+|A1|A2|B1|B2|B3)\b', ' ', n or '')


VIEJOS_POR_CLASE = collections.defaultdict(list)
for e in PV.values(): VIEJOS_POR_CLASE[e.is_a()].append(e)


# piezas de un tipo que no estaba en el IFC viejo: categoría fija según el nombre
REGLAS = [(r'Conducto de ventilaci', 'revoque'), (r'placard', 'puerta_hoja')]


def cat_parecida(e):
    """Categoría de la pieza vieja con el nombre más parecido (misma clase de IFC)."""
    for rx, cat in REGLAS:
        if re.search(rx, e.Name or '', re.I) and any(gc == cat for gc, _, _ in GC): return (cat, None)
    cands = sorted(VIEJOS_POR_CLASE.get(e.is_a(), []), key=lambda x: -difflib.SequenceMatcher(None, limpio(x.Name), limpio(e.Name)).ratio())
    for x in cands[:8]:
        if x.GlobalId in APR: return APR[x.GlobalId]
        m = malla(x)
        if m is None: continue
        ce = votos(m)
        if ce: APR[x.GlobalId] = ce; return ce
    return None


def et_cercano(cat, v):
    """Paso de obra del grupo de esa categoría con triángulos más cerca de la pieza nueva."""
    c = v.mean(0); best = (1e9, None)
    for gc, et, cen in GC:
        if gc != cat: continue
        d = np.min(np.linalg.norm(cen[::max(1, len(cen) // 4000)] - c, axis=1))
        if d < best[0]: best = (d, et)
    return best[1]


for e in quitados:
    quitar(e)
for g in cambiados:
    mv, mn = malla(PV[g]), malla(PN[g])
    if mv is None or mn is None: continue
    if mv[0].shape == mn[0].shape and np.allclose(np.sort(mv[0], 0), np.sort(mn[0], 0), atol=1e-4): continue
    ce = quitar(PV[g])
    if ce:
        # la página puede tener la pieza triangulada distinto que el IFC: además de los centros, se sacan los triángulos
        # de esa categoría que caen enteros en la caja vieja, si la pieza es chica (marcos, hojas, paneles, dinteles)
        for vc in componentes(mv):
            b = caja(vc, 0.003)
            if min(b[1] - b[0], b[3] - b[2], b[5] - b[4]) <= 0.12: OUT['quitar'].append({'cat': ce[0], 'caja': b, 'nombre': PV[g].Name})
        agregar(PN[g], ce)
    elif mv[0].shape == mn[0].shape:
        # pieza que la página no dibuja como malla (los ladrillos van como copias de una caja): si sólo se trasladó,
        # se mueven las copias de ladrillo que caen en su lugar viejo
        d = mn[0].mean(0) - mv[0].mean(0)
        if np.allclose(np.sort(mv[0] + d, 0), np.sort(mn[0], 0), atol=2e-4):
            OUT['mover_ladr'].append({'caja': caja(mv[0], 0.004), 'd': [round(float(x), 4) for x in d], 'nombre': PN[g].Name})
sin_cat = []
for e in agregados:
    m = malla(e)
    if m is None: continue
    ce = cat_parecida(e)
    if ce is None and CAT_DEF: ce = (CAT_DEF, None)
    if ce is None: sin_cat.append(e.Name); continue
    et = et_cercano(ce[0], m[0])
    agregar(e, (ce[0], et if et is not None else ce[1]))

json.dump(OUT, open(salida, 'w'), ensure_ascii=False, separators=(',', ':'))
print('a la página: %d cajas para sacar, %d piezas para agregar' % (len(OUT['quitar']), len(OUT['agregar'])))
print('por categoría:', dict(collections.Counter(a['cat'] for a in OUT['agregar'])))
if OUT['mover_ladr']: print('piezas trasladadas que la página dibuja como ladrillos:', len(OUT['mover_ladr']))
if sin_cat: print('SIN CATEGORÍA (no van a la página):', sin_cat)
