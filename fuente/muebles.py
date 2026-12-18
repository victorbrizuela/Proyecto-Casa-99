"""Muebles de los departamentos para la vista real de la página (Victor 17/12/26: "bloques de verdad de internet").
Modelos de Poly Haven (CC0, polyhaven.com) bajados a /mnt/project-files/casa99-web-texturas/polyhaven-modelos-1k/.
La cama, el sillón, la mesa redonda, las sillas y las mesas de luz se arman acá con cajas de cantos redondeados (18-12-26:
las de Poly Haven se veían antiguas). Si falta la carpeta de Poly Haven, se reusan los otros modelos que ya están en muebles.json. Sale muebles.json (geometría de cada modelo una sola vez + dónde va cada uno)
y lib/tex/muebles/*.jpg. La geometría se simplifica (agrupando vértices cercanos) para que pese poco.
Uso: python3 fuente/muebles.py [carpeta_modelos] [salida.json]
Ubicaciones en coordenadas del modelo (x frente-fondo, y costado, en metros, piso del 1º); se repiten en 2º y 3º.
'mira' es hacia dónde da el frente del mueble en planta: N (+y), S (-y), E (+x), O (-x)."""
import sys, os, json, base64, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_simple import cargar
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
BASE = sys.argv[1] if len(sys.argv) > 1 else '/mnt/project-files/casa99-web-texturas/polyhaven-modelos-1k/'
SAL = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, 'muebles.json')
TEXD = os.path.join(RAIZ, 'lib', 'tex', 'muebles')

# nombre: (carpeta de Poly Haven, celda de simplificación en m, tamaño de textura, escala)
MODELOS = {
    'sofa': ('sofa_02', 0.0, 512, (1, 1, 1)),
    'mesa_ratona': ('modern_coffee_table_01', 0.02, 512, (1, 1, 1)),
    'rack_tv': ('modern_wooden_cabinet', 0.03, 512, (0.75, 1, 1)),
    'mesa': ('round_wooden_table_01', 0.04, 512, (0.72, 0.72, 0.72)),
    'silla': ('dining_chair_02', 0.04, 512, (1, 1, 1)),
    'mesa_luz': ('ClassicNightstand_01', 0.02, 256, (0.9, 0.9, 0.9)),
    'placard': ('drawer_cabinet', 0.02, 512, (1, 1, 1)),
    'biblioteca': ('Shelf_01', 0.0, 256, (1, 1, 1)),
    'planta': ('potted_plant_04', 0.01, 256, (2.6, 2.6, 2.6)),
}

def diezmar(P, N, U, I, c, ub=48):
    if c <= 0: return P, N, U, I
    k = np.c_[np.floor(P / c).astype(np.int64), np.floor(U * ub).astype(np.int64)]
    _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); m = inv.max() + 1
    cnt = np.bincount(inv, minlength=m)[:, None]
    P2 = np.zeros((m, 3)); np.add.at(P2, inv, P); P2 /= cnt
    N2 = np.zeros((m, 3)); np.add.at(N2, inv, N); N2 /= np.linalg.norm(N2, axis=1)[:, None] + 1e-12
    U2 = np.zeros((m, 2)); np.add.at(U2, inv, U); U2 /= cnt
    I2 = inv[I]; ok = (I2[:, 0] != I2[:, 1]) & (I2[:, 1] != I2[:, 2]) & (I2[:, 0] != I2[:, 2])
    return P2, N2, U2, I2[ok]

def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()

def prim(P, N, U, I, tex=None, col=None, brillo=0):
    d = {'p': b64(P.astype(np.float32)), 'n': b64(np.round(N * 127).astype(np.int8)),
         'i': b64(I.astype(np.uint16 if len(P) < 65536 else np.uint32)), 'w': 2 if len(P) < 65536 else 4}
    if U is not None: d['u'] = b64(U.astype(np.float32))
    if tex: d['tex'] = tex
    if col: d['col'] = col
    if brillo: d['br'] = brillo
    return d

def caja(x0, x1, y0, y1, z0, z1):
    V = []; Nn = []; Ii = []
    for eje in range(3):
        for s in (0, 1):
            k = len(V); a, b = [e for e in range(3) if e != eje]
            lo = [x0, y0, z0]; hi = [x1, y1, z1]
            for ua, ub in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]; p[eje] = (lo, hi)[s][eje]; p[a] = (lo, hi)[ua][a]; p[b] = (lo, hi)[ub][b]; V.append(p)
                n = [0, 0, 0]; n[eje] = 1 if s else -1; Nn.append(n)
            Ii += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return np.array(V, float), np.array(Nn, float), np.array(Ii)

def caja_r(x0, x1, y0, y1, z0, z1, r=0.02, n=5):
    """Caja con cantos redondeados (radio r), normales suaves. n: divisiones por cara."""
    h = np.array([(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2]); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    r = min(r, *(h * 0.98)); V = []; Nn = []; Ii = []
    t = np.linspace(-1, 1, n + 1)
    for eje in range(3):
        for s in (-1, 1):
            a, b = [e for e in range(3) if e != eje]; k = len(V)
            for i in range(n + 1):
                for j in range(n + 1):
                    q = np.zeros(3); q[eje] = s; q[a] = t[i]; q[b] = t[j]
                    pt = q * h; ins = np.clip(pt, -(h - r), h - r); d = pt - ins; L = np.linalg.norm(d)
                    nn = d / L if L > 1e-9 else q
                    V.append(c + ins + nn * r); Nn.append(nn)
            for i in range(n):
                for j in range(n):
                    v0 = k + i * (n + 1) + j; v1 = v0 + n + 1
                    tri = [(v0, v1, v1 + 1), (v0, v1 + 1, v0 + 1)]
                    # orientar hacia afuera
                    if (s > 0) != (eje == 1): tri = [(x, z, y) for x, y, z in tri]
                    Ii += tri
    return np.array(V, float), np.array(Nn, float), np.array(Ii)

def cilindro(cx, cz, r, y0, y1, seg=16):
    V = []; Nn = []; Ii = []
    for k in range(seg + 1):
        a = 2 * np.pi * k / seg; x, z = np.cos(a), np.sin(a)
        V += [(cx + r * x, y0, cz + r * z), (cx + r * x, y1, cz + r * z)]; Nn += [(x, 0, z), (x, 0, z)]
    for k in range(seg):
        i = 2 * k; Ii += [(i, i + 1, i + 3), (i, i + 3, i + 2)]
    for y, ny in ((y0, -1), (y1, 1)):
        c0 = len(V); V.append((cx, y, cz)); Nn.append((0, ny, 0))
        for k in range(seg + 1):
            a = 2 * np.pi * k / seg; V.append((cx + r * np.cos(a), y, cz + r * np.sin(a))); Nn.append((0, ny, 0))
        for k in range(seg):
            Ii.append((c0, c0 + 2 + k, c0 + 1 + k) if ny > 0 else (c0, c0 + 1 + k, c0 + 2 + k))
    return np.array(V, float), np.array(Nn, float), np.array(Ii)

def juntar(piezas, brillo=None):
    """piezas: lista de ((V, N, I), color). Junta por color en un prim cada uno."""
    out = {}
    for (V, Nn, I), col in piezas:
        if col in out:
            P0, N0, I0 = out[col]; out[col] = (np.r_[P0, V], np.r_[N0, Nn], np.r_[I0, I + len(P0)])
        else: out[col] = (V, Nn, I)
    return [prim(P, Nn, None, I, col=col) for col, (P, Nn, I) in out.items()]

# Colores de los muebles armados acá: roble claro, blanco, tela beige, metal negro y un acento terracota.
ROBLE, BLANCO, TELA, NEGRO, ACENTO, SABANA = '#c49a6c', '#f4f2ee', '#b7ab9b', '#2b2b2d', '#b9694d', '#ecebe7'

def cama():
    """Cama de 2 plazas moderna: base de roble, colchón, acolchado blanco con manta terracota a los pies,
    almohadas y respaldo tapizado. Frente (pies) hacia +z, respaldo en -z."""
    return juntar([
        (caja_r(-0.73, 0.73, 0.08, 0.30, -0.98, 0.98, 0.015, 3), ROBLE),          # base
        (caja_r(-0.70, 0.70, 0.29, 0.50, -0.95, 0.95, 0.05, 4), SABANA),          # colchón
        (caja_r(-0.74, 0.74, 0.34, 0.56, -0.55, 0.98, 0.06, 5), BLANCO),          # acolchado
        (caja_r(-0.75, 0.75, 0.40, 0.575, 0.45, 0.88, 0.03, 4), ACENTO),          # manta a los pies
        (caja_r(-0.64, -0.06, 0.50, 0.66, -0.93, -0.58, 0.07, 5), SABANA),        # almohadas
        (caja_r(0.06, 0.64, 0.50, 0.66, -0.93, -0.58, 0.07, 5), SABANA),
        (caja_r(-0.78, 0.78, 0.08, 1.02, -1.04, -0.96, 0.03, 4), TELA),           # respaldo tapizado
    ])

def mesa_redonda():
    """Mesa redonda de 0,90 m: tapa de roble, pie central y base negros."""
    return juntar([(cilindro(0, 0, 0.45, 0.715, 0.745, 40), ROBLE), (cilindro(0, 0, 0.04, 0.03, 0.715, 12), NEGRO),
                   (cilindro(0, 0, 0.24, 0.0, 0.03, 28), NEGRO)])

def silla():
    """Silla de comedor: asiento y respaldo de roble, patas de caño negro. Frente hacia +z."""
    pz = []
    for x in (-0.19, 0.19):
        for z in (-0.18, 0.18):
            pz.append((cilindro(x, z, 0.012, 0.0, 0.44, 8), NEGRO))
    pz += [((caja_r(-0.22, 0.22, 0.44, 0.47, -0.21, 0.21, 0.012, 3)), ROBLE),
           ((caja_r(-0.21, 0.21, 0.62, 0.84, -0.225, -0.195, 0.012, 3)), ROBLE),
           (cilindro(-0.19, -0.21, 0.012, 0.44, 0.84, 8), NEGRO), (cilindro(0.19, -0.21, 0.012, 0.44, 0.84, 8), NEGRO)]
    return juntar(pz)

def mesa_luz():
    """Mesa de luz: cajón blanco sobre patas de roble. Frente hacia +z."""
    pz = [(caja_r(-0.23, 0.23, 0.18, 0.55, -0.19, 0.19, 0.015, 3), BLANCO), (caja_r(-0.23, 0.23, 0.55, 0.57, -0.19, 0.19, 0.008, 2), ROBLE),
          (caja_r(-0.07, 0.07, 0.42, 0.44, 0.185, 0.2, 0.005, 2), ROBLE)]
    for x in (-0.19, 0.19):
        for z in (-0.15, 0.15):
            pz.append((cilindro(x, z, 0.015, 0.0, 0.18, 8), ROBLE))
    return juntar(pz)

def sofa():
    """Sillón de 3 cuerpos (1,80 x 0,82 m) de tela gris cálido, almohadones sueltos y patas negras. Frente hacia +z."""
    GRIS = '#a19e96'
    pz = [(caja_r(-0.90, 0.90, 0.10, 0.40, -0.41, 0.41, 0.04, 4), GRIS),                       # base
          (caja_r(-0.90, -0.74, 0.10, 0.62, -0.41, 0.41, 0.05, 4), GRIS),                     # brazos
          (caja_r(0.74, 0.90, 0.10, 0.62, -0.41, 0.41, 0.05, 4), GRIS),
          (caja_r(-0.74, 0.74, 0.10, 0.78, -0.41, -0.22, 0.05, 4), GRIS)]                     # respaldo
    for x0, x1 in ((-0.74, -0.005), (0.005, 0.74)):
        pz.append((caja_r(x0, x1, 0.38, 0.50, -0.22, 0.40, 0.05, 4), GRIS))                    # asientos
        pz.append((caja_r(x0 + 0.02, x1 - 0.02, 0.48, 0.80, -0.24, -0.10, 0.07, 5), GRIS))     # almohadones del respaldo
    pz.append((caja_r(-0.70, -0.36, 0.50, 0.80, -0.12, -0.02, 0.08, 5), ACENTO))               # almohadón de color
    for x in (-0.82, 0.82):
        for z in (-0.33, 0.33):
            pz.append((cilindro(x, z, 0.02, 0.0, 0.10, 8), NEGRO))
    return juntar(pz)

ARMADOS = {'cama': cama, 'mesa': mesa_redonda, 'silla': silla, 'mesa_luz': mesa_luz, 'sofa': sofa}

def modelo(nombre, carpeta, c, tam, esc):
    prs = cargar(os.path.join(BASE, carpeta), carpeta)
    P = np.concatenate([p['P'] for p in prs]); mn, mx = P.min(0), P.max(0)
    centro = np.array([(mn[0] + mx[0]) / 2, mn[1], (mn[2] + mx[2]) / 2]); esc = np.array(esc, float)
    out = []; tris = 0; texs = {}
    for k, p in enumerate(prs):
        Pq, Nq, Uq, Iq = diezmar(p['P'], p['N'], p['U'], p['I'], c, 16 if nombre in ('silla', 'mesa', 'planta') else 48)
        Pq = (Pq - centro) * esc; Nq = Nq / esc; Nq /= np.linalg.norm(Nq, axis=1)[:, None] + 1e-12
        tex = None
        if p['tex']:
            if p['tex'] not in texs:
                f = f'{nombre}_{len(texs)}.jpg'
                im = Image.open(p['tex']).convert('RGB').resize((tam, tam), Image.LANCZOS)
                im.save(os.path.join(TEXD, f), quality=80, optimize=True, progressive=True)
                texs[p['tex']] = 'lib/tex/muebles/' + f
            tex = texs[p['tex']]
        col = None
        if not tex:
            r, g, b = [int(255 * v) for v in p['col'][:3]]; col = f'#{r:02x}{g:02x}{b:02x}'
        out.append(prim(Pq, Nq, Uq, Iq, tex, col, 1 if 'glass' in (p['mat'] or '') else 0)); tris += len(Iq)
    tam_m = (mx - mn) * esc
    return out, tris, tam_m

# --- dónde va cada mueble (piso del 1º; se repite en 2º y 3º) ---
A2 = [('cama', 0.95, 2.22, 'S'), ('mesa_luz', 2.05, 3.03, 'S'), ('placard', 1.30, 0.37, 'N'),
      ('sofa', 1.90, 6.17, 'S'), ('mesa_ratona', 1.90, 5.30, 'E'), ('rack_tv', 1.50, 3.61, 'N'),
      ('mesa', 3.75, 5.65, 'N'), ('silla', 3.75, 6.25, 'S'), ('silla', 3.13, 5.65, 'E'), ('silla', 3.75, 5.05, 'N'),
      ('planta', 0.35, 6.35, 'S'), ('biblioteca', 4.44, 6.00, 'O')]
A1 = [('rack_tv', 2.85, 9.68, 'S'), ('sofa', 2.85, 7.60, 'N'), ('mesa_ratona', 2.85, 8.75, 'E'),
      ('mesa', 1.20, 8.30, 'N'), ('silla', 1.80, 8.30, 'O'), ('silla', 1.20, 8.90, 'S'), ('silla', 1.20, 7.70, 'N'),
      ('biblioteca', 4.30, 9.30, 'O'), ('planta', 0.35, 9.70, 'S'),
      ('cama', 5.40, 8.91, 'S'), ('mesa_luz', 6.45, 9.72, 'S')]
B1 = [('cama', 11.70, 8.91, 'S'), ('mesa_luz', 10.65, 9.72, 'S'), ('mesa_luz', 12.75, 9.72, 'S'), ('placard', 12.45, 6.99, 'N'),
      ('mesa', 16.40, 8.35, 'N'), ('silla', 16.40, 8.95, 'S'), ('silla', 16.40, 7.75, 'N'), ('planta', 16.95, 9.70, 'S')]
B3 = [('cama', 11.70, 1.14, 'N'), ('mesa_luz', 10.65, 0.33, 'N'), ('mesa_luz', 12.75, 0.33, 'N'), ('placard', 12.45, 3.01, 'S'),
      ('mesa', 16.40, 1.65, 'N'), ('silla', 16.40, 2.25, 'S'), ('silla', 16.40, 1.05, 'N'), ('planta', 16.95, 0.35, 'S')]
B2 = [('cama', 15.00, 5.56, 'S'), ('mesa_luz', 13.95, 6.37, 'S'), ('mesa_luz', 16.05, 6.37, 'S'), ('placard', 14.55, 3.65, 'N'),
      ('mesa', 16.50, 4.15, 'N'), ('silla', 15.90, 4.15, 'E'), ('silla', 16.50, 4.75, 'S'), ('planta', 17.00, 6.35, 'S')]
YAW = {'S': 0.0, 'E': 90.0, 'N': 180.0, 'O': -90.0}

def main():
    os.makedirs(TEXD, exist_ok=True)
    if os.path.isdir(BASE):   # se rehacen las texturas sólo si están los modelos originales
        for f in os.listdir(TEXD):
            if f.endswith('.jpg'): os.remove(os.path.join(TEXD, f))
    M = {}; tot = {}
    for nom, f in ARMADOS.items():
        M[nom] = {'prims': f()}; tot[nom] = sum(len(base64.b64decode(p['i'])) // (p['w'] * 3) for p in M[nom]['prims'])
    previo = json.load(open(SAL)) if os.path.exists(SAL) else None
    for nom, (carp, c, tam, esc) in MODELOS.items():
        if nom in ARMADOS: continue
        if not os.path.isdir(os.path.join(BASE, carp)):
            # sin la carpeta de Poly Haven se reusa el modelo que ya estaba en muebles.json (y su textura)
            M[nom] = previo['modelos'][nom]; tot[nom] = sum(len(base64.b64decode(p['i'])) // (p['w'] * 3) for p in M[nom]['prims'])
            print(f'{nom:12s} reusado de muebles.json'); continue
        pr, t, tm = modelo(nom, carp, c, tam, esc); M[nom] = {'prims': pr}; tot[nom] = t
        print(f'{nom:12s} {carp:24s} {t:6d} triángulos, {tm[0]:.2f} x {tm[2]:.2f} x {tm[1]:.2f} m')
    ub = []
    for niv, z0 in ((2, 2.8), (3, 5.6), (4, 8.4)):
        for dep, L in (('A1', A1), ('A2', A2), ('B1', B1), ('B2', B2), ('B3', B3)):
            for m, x, y, mira in L:
                ub.append({'m': m, 'x': round(x - 8.525, 3), 'y': z0, 'z': round(5.025 - y, 3), 'r': YAW[mira], 'niv': niv, 'd': dep})
    json.dump({'modelos': M, 'ubic': ub, 'fuente': 'Poly Haven (CC0); cama, sillón, mesa, sillas y mesas de luz armados a mano'}, open(SAL, 'w'), separators=(',', ':'))
    tt = sum(tot[u['m']] for u in ub)
    print(f'{len(ub)} muebles, {tt} triángulos en total, {os.path.getsize(SAL) / 1e6:.2f} MB + texturas {sum(os.path.getsize(os.path.join(TEXD, f)) for f in os.listdir(TEXD) if f.endswith('.jpg')) / 1e6:.2f} MB')

main()
