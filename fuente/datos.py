#!/usr/bin/env python3
"""Arma datos.json de la página de Casa 99 a partir de las planillas del proyecto.
Uso: python3 datos.py SALIDA_DIR
Lee de /mnt/project-files. Cuando exista el libro unificado, cambiar las rutas de abajo."""
import sys, os, json, re, glob, datetime, subprocess, shutil, tempfile
import openpyxl

PF = os.environ.get('CASA99_PLANILLAS', '/mnt/project-files')  # carpeta con las planillas del proyecto
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/user/art'
F_LIBRO = PF + '/casa99-computo-etapas/CASA 99 - COMPUTO.xlsx'  # nombre fijo desde el 17-12-26; las versiones viejas van a superados/
if not os.path.exists(F_LIBRO): F_LIBRO = sorted(glob.glob(PF + '/casa99-computo-etapas/CASA 99 - COMPUTO, PRESUPUESTO Y FLUJO*.xlsx'), key=os.path.getmtime)[-1]
F_FLUJO = sorted(glob.glob(PF + '/casa99-flujo/CASA 99 - FLUJO DE FONDOS*.xlsx'), key=os.path.getmtime)[-1]  # el de 3 etapas, solo para compras a adelantar y equipos
F_ARM = sorted(glob.glob(PF + '/casa99-estructura/CASA 99 - PLANILLA DE ARMADURAS*.xlsx'), key=os.path.getmtime)[-1]
F_MEM = sorted(glob.glob(PF + '/casa99-estructura/CASA 99 - MEMORIA DE CALCULO*.html'), key=os.path.getmtime)[-1]
F_ELEC = sorted(glob.glob(PF + '/casa99-instalaciones/electrica/etapa1/CASA 99 - MATERIALES ELECTRICOS*.xlsx'), key=os.path.getmtime)[-1]
F_DEC = PF + '/casa99-modelo/etapa5/CASA 99 - ETAPA 5 - DECISIONES Y SUPUESTOS.txt'

def entre_par(f):
    m = re.search(r'\(([^)]*)\)', os.path.basename(f))   # desde el 17-12-26 los archivos van con nombre simple, sin paréntesis
    return m.group(1) if m else datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%d-%m-%y')
def wb(f): return openpyxl.load_workbook(f, data_only=True)
def filas(ws, desde=1):
    for r in ws.iter_rows(min_row=desde, values_only=True):
        yield list(r)
def num(v):
    if isinstance(v, (int, float)): return round(float(v), 2)
    return None
def txt(v):
    if v is None: return ''
    if isinstance(v, float): return ('%.2f' % v).rstrip('0').rstrip('.').replace('.', ',')
    if isinstance(v, datetime.datetime): return v.strftime('%m-%Y')
    return str(v).strip()
def M(v): return ('%.1f' % (v / 1e6)).replace('.', ',') + ' M'
def pesos(v): return '$ ' + f'{round(v):,}'.replace(',', '.')
def cant(v, u):
    if v is None or v == '': return ''
    return txt(num(v) if isinstance(v, (int, float)) else v) + (' ' + str(u) if u else '')

P = {}
fuentes = []
def fuente(f): fuentes.append(os.path.relpath(f, PF).split('/')[-1] + ' (' + datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%d-%m %H:%M') + ')')

# ---------------- libro único: cómputo, compras y flujo ----------------
fuente(F_LIBRO)
W = wb(F_LIBRO)
E7 = ['E%d' % i for i in range(1, 8)]
def fecha(v): return v.strftime('%m-%Y') if isinstance(v, datetime.datetime) else txt(v)
res = {}; rub_et = []; modo = None
for r in filas(W['RESUMEN']):
    if r[0] == 'Etapa': modo = 'e'; continue
    if r[0] == 'Rubro': modo = 'r'; continue
    if modo == 'e' and r[0] in E7 + ['TOTAL']:
        res[r[0]] = dict(incl=txt(r[1]), mat=num(r[2]) or 0, mo=num(r[3]) or 0, costo=num(r[4]) or 0, acopio=num(r[5]) or 0, falta=num(r[6]) or 0, falta12=num(r[7]) or 0, sinp=r[8] or 0)
        if r[0] == 'TOTAL': modo = None
    elif modo == 'r' and r[0]:
        if r[0] == 'TOTAL': modo = None; continue
        if any(num(x) for x in r[1:9]): rub_et.append([txt(r[0])] + [num(x) or 0 for x in r[1:9]])
comp = []; compras = []
for r in filas(W['COMPUTO'], 5):
    if not isinstance(r[0], int): continue
    precio = num(r[13]) or 0
    estado = txt(r[18]) or ('FALTANTE' if not precio else '')
    insumo = (cant(r[9], r[10]) + ' · ' if r[9] is not None else '') + txt(r[12])
    medido = cant(r[6], r[7])
    nota = '; '.join(x for x in [txt(r[20]), txt(r[19])] if x)
    comp.append([txt(r[3]), txt(r[1]), txt(r[4]), medido, insumo, precio or None, num(r[14]) or 0, num(r[17]) or 0, estado, nota, r[0]])
    if (num(r[16]) or 0) > 0 or (num(r[17]) or 0) > 0 or not precio:
        compras.append([txt(r[1]), txt(r[1]) + ' · ' + txt(r[2]), txt(r[3]), txt(r[4]), cant(r[16] if r[16] is not None else r[9], r[10]), precio or None, num(r[17]) or 0, estado, txt(r[19])])
orden = {}
for x in comp: orden.setdefault(x[0], len(orden))
comp.sort(key=lambda x: (orden[x[0]], x[10]))
comp = [x[:10] for x in comp]
insumos = []; sinp = []
for r in filas(W['INSUMOS'], 4):
    if not r[0]: continue
    insumos.append([txt(r[0]), txt(r[1]), txt(r[2]), num(r[3]) or None, txt(r[4]) or ('FALTANTE' if not num(r[3]) else ''), txt(r[5]), r[7] or 0, num(r[9]) or 0])
    if txt(r[4]) == 'FALTANTE' or not num(r[3]):
        sinp.append([txt(r[1]), 'FALTANTE', txt(r[2]), r[7] or 0, txt(r[5])])
yac = [[txt(r[0]), cant(r[1], ''), txt(r[2]), txt(r[3])] for r in filas(W['YA COMPRADO'], 4) if r[0]]
sist = [[txt(r[0]), txt(r[1]), txt(r[2])] for r in filas(W['SISTEMAS ELEGIDOS'], 4) if r[0]]
movidas = [[txt(r[0]), txt(r[1]), txt(r[2]), txt(r[3])] for r in filas(W['MOVIDAS'], 4) if r[0]]
cambios = [[txt(r[0]), txt(r[1]), txt(r[2]), txt(r[3])] for r in filas(W['CAMBIOS'], 4) if r[0]]
med = [[txt(r[0])] + [num(x) for x in r[1:9]] for r in filas(W['MEDICIONES'], 5) if r[0] and any(isinstance(x, (int, float)) for x in r[1:9])]
logica = []; reglas = []; modo = None
for r in filas(W['LEEME']):
    t = txt(r[0])
    if t.startswith('LÓGICA'): modo = 'l'; continue
    if t.startswith('REGLAS'): modo = 'r'; continue
    if t.startswith('FUENTES'): modo = None; continue
    if modo == 'l' and t: logica.append(re.sub(r'^\d+\.\s*', '', t))
    if modo == 'r' and t: reglas.append(t.lstrip('• '))
# flujo de 7 etapas
F = W['FLUJO']; fdat = []; fcal = []; fres = {}; fmes = []; modo = 'd'
for r in filas(F, 4):
    a = r[0]
    if a == 'Etapa': modo = 'c'; continue
    if isinstance(a, str) and a.startswith('RESULTADOS'): modo = 'r'; continue
    if a == 'Mes': modo = 'm'; continue
    if modo == 'd':
        if a and r[1] is not None: fdat.append([txt(a), (('%d %%' % round(r[1] * 100)) if isinstance(r[1], float) and r[1] < 1 else (fecha(r[1]) if isinstance(r[1], datetime.datetime) else (pesos(r[1]) if isinstance(r[1], (int, float)) and r[1] > 1000 else txt(r[1])))), txt(r[2])])
    elif modo == 'c' and a in E7 + ['TOTAL']:
        fcal.append([txt(a), num(r[3]), num(r[4]), num(r[5]), num(r[7]), num(r[8]), txt(r[9]), txt(r[10]), fecha(r[11]), txt(r[12]), num(r[13])])
    elif modo == 'r' and a: fres[txt(a)] = r[1]
    elif modo == 'm' and isinstance(a, int) and a <= 36:
        fmes.append([a, fecha(r[1]), num(r[2]), num(r[3]), num(r[4]), num(r[6]), txt(r[7])])
aportes = []; fap = []; ult_ = None
for r in filas(W['FLUJO APORTE']):
    t = txt(r[0])
    if t.startswith('Aporte por mes') and isinstance(r[1], (int, float)): aportes.append((re.sub(r'\s*\(\$\)', '', t), r[1]))
    if r[0] == 'Etapa': continue
    if t.startswith(('Caso', 'Termina')) and isinstance(r[1], (int, float)): ult_ = [re.sub(r':?\s*termina en el mes|\s*\(mes\)', '', t)] + [txt(x) for x in r[1:8]]
    elif t == 'Fecha' and ult_ and r[1] is not None:
        fap.append([ult_[0]] + ['mes %s (%s)' % (m, fecha(f)) for m, f in zip(ult_[1:], r[1:8])]); ult_ = None
    if t.isupper() and len(t) > 10 and fap: break
def fr(k): return next((v for kk, v in fres.items() if kk.startswith(k)), None)
# del flujo viejo (14-12): compras a adelantar, equipos y lo que queda afuera
fuente(F_FLUJO)
FL = wb(F_FLUJO)
afuera = []; on = False
for r in filas(FL['Supuestos']):
    t = ' '.join(str(c) for c in r if c is not None)
    if 'QUEDA AFUERA' in t.upper(): on = True; continue
    if on:
        if not t.strip(): break
        afuera.append(t.lstrip('• ').strip())
tres = []; equipos = []; modo = None
for r in filas(FL['Plan de compras']):
    a = r[0]
    if isinstance(a, str) and a.startswith('Las 3 compras'): modo = 'tres'; continue
    if a == 'Equipo': modo = 'eq'; continue
    if modo == 'tres' and isinstance(a, str) and a[:1].isdigit(): tres.append([a, num(r[5]), num(r[8])])
    if modo == 'tres' and isinstance(a, str) and a.startswith('Total'): modo = None
    if modo == 'eq':
        if a is None: modo = None; continue
        equipos.append([txt(a), cant(r[1], r[2]), num(r[5]), txt(r[6]), txt(r[9])])

# ---------------- estructura ----------------
fuente(F_ARM)
A = wb(F_ARM)
arm_res = []; cambios = []; adopt = alt = None
for r in filas(A['RESUMEN'], 5):
    if r[0] and r[1] is not None and isinstance(r[6], (int, float)):
        arm_res.append([txt(r[0])] + [num(x) for x in r[1:7]])
        if str(r[0]).startswith('ADOPTADO'): adopt = r[6]
        if str(r[0]).startswith('Alternativa'): alt = r[6]
    elif isinstance(r[0], str) and r[0].startswith('- '):
        cambios.append(r[0][2:])
arm = []
for s in A.sheetnames[1:]:
    for r in filas(A[s], 2):
        if r[0] and r[3]:
            arm.append([s, txt(r[0]), txt(r[1]), txt(r[2]), txt(r[3]), num(r[4]), num(r[5]), num(r[6]), num(r[7]) or 0, txt(r[8])])
fuente(F_MEM)
shutil.copy(F_MEM, os.path.join(OUT, 'memoria.html'))

# ---------------- eléctrica ----------------
fuente(F_ELEC)
E = wb(F_ELEC)
elmat = []; eltot = 0
for r in filas(E['Materiales etapa 1'], 4):
    if r[0] and r[1]:
        f_ = txt(r[6]); e_ = 'FALTANTE' if (not num(r[4]) or f_.upper().startswith('FALTANTE')) else 'con precio'
        elmat.append([txt(r[0]), txt(r[1]), cant(r[2], r[3]), num(r[4]) or None, num(r[5]) or 0, e_, '; '.join(x for x in [f_ if e_ != 'FALTANTE' else '', txt(r[7])] if x)])
pot = []; pot_et = []; pot_nota = []; m_ = 'c'
for r in filas(E['Potencia'], 4):
    t = [txt(x) for x in r if x is not None]
    if not t: continue
    if t[0] == 'Etapa': m_ = 'e'; continue
    if len(t) == 1: pot_nota.append(t[0]); continue
    if m_ == 'c': pot.append((t + ['', ''])[:3])
    else: pot_et.append([t[0]] + [num(x) for x in r[1:6]])

# ---------------- planos ----------------
PZ = PF + '/casa99-instalaciones/piezas/'
def vnum(f):
    m = re.search(r'V(\d+)', os.path.basename(f)); return int(m.group(1)) if m else 0
def ult(*pats):
    c = []
    for pat in pats: c = c or glob.glob(PZ + pat) or glob.glob(PZ + 'SUPERADOS/' + pat)   # si otro trabajo movió la última versión a SUPERADOS mientras arma la nueva
    return max(c, key=lambda f: (vnum(f), os.path.getmtime(f)))
def ver(f): return ('V%d' % vnum(f)) if vnum(f) else datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%d-%m-%y')
# Desde el V18 (17-12-26) los planos vienen partidos: "CASA 99 - PLANOS - JUEGO COMPLETO n de 7 (...).pdf"
# y "CASA 99 - PLANOS - SANITARIAS n de 4 (...).pdf". Si están, se unen en un solo PDF temporal.
PDFS = PF + '/casa99/manes/salidas/PDF/'   # desde el 19-12-26 los PDF vigentes del CAD están acá, con nombre simple
def partes(nombre, sin=None, solo=None):
    # 19-12-26: "CASA 99 - PLANOS - JUEGO COMPLETO n de 7 (...).pdf" en casa99/manes/salidas/PDF
    # V23 (18-12-26): "CASA 99 - JUEGO COMPLETO n de 5.pdf" en piezas
    c = glob.glob(PDFS + 'CASA 99 - PLANOS - %s * de *.pdf' % nombre) or glob.glob(PZ + 'CASA 99 - PLANOS - %s * de *.pdf' % nombre) or glob.glob(PZ + 'CASA 99 - %s * de *.pdf' % nombre)
    if sin: c = [f for f in c if sin not in os.path.basename(f).lower()]
    if solo: c = [f for f in c if solo in os.path.basename(f).lower()]
    c = sorted(c, key=lambda f: int(re.search(r' (\d+) de \d+', os.path.basename(f)).group(1)))
    if not c: return None
    u = os.path.join(tempfile.gettempdir(), 'CASA 99 - PLANOS - %s%s (partes unidas).pdf' % (nombre, ' ' + solo if solo else ''))
    subprocess.run(['pdfunite'] + c + [u] if len(c) > 1 else ['cp', c[0], u], check=True)
    os.utime(u, (max(os.path.getmtime(f) for f in c),) * 2)
    return u
_jc = partes('JUEGO COMPLETO', sin='municipales') or ult('CASA 99 - V* JUEGO COMPLETO DE LAMINAS*.pdf')
_is = partes('SANITARIAS') or ult('CASA 99 - V* LAMINAS SANITARIAS*.pdf')
juegos = [('jc', 'Juego completo de láminas %s (arquitectura, estructura e instalaciones)' % ver(_jc), _jc),
          ('is', 'Láminas sanitarias %s (IS-01 a IS-08, IG-01 e IG-02)' % ver(_is), _is),
          ('ie', 'Eléctrica etapa 1: IE-01, IE-02 y unifilar (vista previa)', sorted(glob.glob(PF + '/casa99-instalaciones/electrica/etapa1/*VISTA PREVIA*.pdf'), key=os.path.getmtime)[-1])]
# Juego municipal: su carátula M-00 tiene la dirección y los datos catastrales del lote:
# esa lámina no se publica (se borran sus imágenes y no entra en la galería).
_mu = [x for x in [partes('JUEGO COMPLETO', solo='municipales')] if x] or glob.glob(PZ + 'CASA 99 - MUNICIPAL ETAPA 1*.pdf')
if _mu: juegos.append(('mu', 'Juego municipal (M-01 a M-05; la carátula M-00 no se publica)', max(_mu, key=os.path.getmtime)))
# vistas previas: se rehacen solo si cambió el PDF de origen
os.makedirs(os.path.join(OUT, 'planos'), exist_ok=True)
_stf = os.path.join(OUT, 'planos', 'origen.json')
_st = json.load(open(_stf)) if os.path.exists(_stf) else {}
for k, tit, f in juegos:
    firma = os.path.basename(f) + '|' + str(int(os.path.getmtime(f)))
    if _st.get(k) == firma: continue
    for v in glob.glob(os.path.join(OUT, 'planos', k + '-*.jpg')) + glob.glob(os.path.join(OUT, 'planos', 't-' + k + '-*.jpg')): os.remove(v)
    subprocess.run(['pdftoppm', '-jpeg', '-jpegopt', 'quality=72', '-r', '90', f, os.path.join(OUT, 'planos', k)], check=True)
    for v in glob.glob(os.path.join(OUT, 'planos', k + '-*.jpg')):
        subprocess.run(['convert', v, '-resize', '420x', '-quality', '70', os.path.join(OUT, 'planos', 't-' + os.path.basename(v))], check=True)
    _st[k] = firma
json.dump(_st, open(_stf, 'w'), indent=1)
# Nombres de las láminas cuando el PDF no trae texto (los del CAD del 19-12 salen como dibujo): mismo orden que el índice 00.
_JC = ['00 · Índice de láminas', 'AR-01 · Muros: planta tipo', 'AR-02 · Muros: planta baja', 'AR-03 · Cortes A-A y B-B', 'AR-04 · Fachada de frente',
       'AR-05 · Planta de techos', 'ES-01 · Fundaciones, encadenado y columnas', 'ES-02 · Losa tipo: vigas y viguetas',
       'IS-01 · Desagües cloacales y ventilación 1:50', 'IS-02 · Desagües cloacales y ventilación 1:20', 'IS-03 · Agua fría y caliente 1:50',
       'IS-04 · Agua fría y caliente 1:20', 'IS-05 · Planta baja: cloacal, biodigestores y pozo', 'IS-06 · Vistas de los núcleos B1 y B2',
       'IS-07 · Vistas de los núcleos A1 y A2', 'IS-08 · Losa tipo: pases sanitarios', 'IG-01 · Gas envasado (solo cocina)',
       'IG-02 · Gas envasado: gabinetes de garrafas', 'IE-01 · Instalación eléctrica', 'IE-02 · Losa tipo: cañería eléctrica y bocas', 'ET-01 · Etapas de obra']
NOMBRES = {'jc': _JC, 'is': _JC[8:18], 'mu': ['M-00 · Carátula', 'M-01 · Planta baja', 'M-02 · Planta 1º piso, bloque A', 'M-03 · Techo provisorio +5,60, bloque A',
                                             'M-04 · Corte A-A', 'M-05 · Fachada de frente hasta +5,60']}
gal = {}
for k, tit, f in juegos:
    fuente(f)
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', f], capture_output=True, text=True).stdout).group(1))
    its = []
    for i in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-layout', f, '-'], capture_output=True, text=True).stdout
        cods = re.findall(r'\b((?:M|A|E|IS|IE|IG|IC|D|S|C|T|ES|CT|PL|DS)-\d{2}[A-Z]?)\b', t)
        lin = [l.strip() for l in t.splitlines() if len(l.strip()) > 8]
        nombre = cods[0] if cods else ''
        # nombre de la lámina: la línea más larga en mayúsculas que no sea el título del proyecto
        tl = [re.sub(r'\s{2,}', ' · ', l) for l in lin if l.upper() == l and 'CASA 99' not in l and len(l) < 90 and re.search('[A-Z]{4}', l)]
        desc = tl[0] if tl else ''
        nn = len(str(n))
        img = 'planos/%s-%s.jpg' % (k, str(i).zfill(nn))
        th = 'planos/t-%s-%s.jpg' % (k, str(i).zfill(nn))
        if not nombre and not desc and len(NOMBRES.get(k, [])) == n: desc = NOMBRES[k][i - 1]
        its.append({'src': img, 'thumb': th, 'tit': ('Lámina %d' % i) + (' · ' + nombre if nombre else '') + (' · ' + desc[:70] if desc else '')})
    if k == 'mu':
        for v in (its[0]['src'], its[0]['thumb']):
            if os.path.exists(os.path.join(OUT, v)): os.remove(os.path.join(OUT, v))
        its = its[1:]
    gal[k] = (tit, its)

# ---------------- decisiones del modelo ----------------
dec = []
# Decisiones que mencionan la ubicación exacta del lote no se publican. La lista de palabras
# está fuera del repositorio: un archivo con una palabra o frase por línea, indicado con
# CASA99_PRIVADO (por defecto fuente/privado.txt, que no se sube). Sin ese archivo se omiten
# todas las decisiones, para no publicar nada por error.
_privf = os.environ.get('CASA99_PRIVADO', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'privado.txt'))
_priv = [l.strip() for l in open(_privf, encoding='utf-8')] if os.path.exists(_privf) else []
_priv = [l for l in _priv if l and not l.startswith('#')]
PRIV = re.compile('|'.join(re.escape(w) for w in _priv), re.I) if _priv else re.compile(r'.', re.S)
if os.path.exists(F_DEC):
    fuente(F_DEC)
    cur = None
    for l in open(F_DEC, encoding='utf-8', errors='replace'):
        l = l.rstrip()
        m = re.match(r'^(\d+)\.\s+(.*)', l)
        if m:
            if cur: dec.append(cur)
            cur = [int(m.group(1)), m.group(2)]
        elif cur and l.startswith('  '):
            cur[1] += ' ' + l.strip()
        elif cur and not l.strip():
            dec.append(cur); cur = None
    if cur: dec.append(cur)
    dec = [d for d in dec if not PRIV.search(d[1])]

# ================= pestañas =================
P['etapas'] = [
    {'t': 'h1', 'x': 'Las 7 etapas de la obra'},
    {'t': 'p', 'x': 'Bloque A primero. Cada etapa deja departamentos terminados para alquilar antes de seguir. Montos en pesos de diciembre 2026, sin contingencia salvo donde se dice; lo que figura como FALTANTE suma $0, así que el total real va a ser mayor.', 'c': 'mut'},
    {'t': 'kpis', 'items': [
        {'n': 'Costo total de las 7 etapas', 'v': M(res['TOTAL']['costo']), 'x': 'materiales ' + M(res['TOTAL']['mat']) + ' + mano de obra ' + M(res['TOTAL']['mo'])},
        {'n': 'Sale del acopio (ya comprado)', 'v': M(res['TOTAL']['acopio'])},
        {'n': 'Falta pagar', 'v': M(res['TOTAL']['falta']), 'x': 'con 12 % de contingencia: ' + M(res['TOTAL']['falta12'])},
        {'n': 'Filas sin precio', 'v': txt(res['TOTAL']['sinp']), 'x': 'ver Cómputo y Pendientes'}]},
    {'t': 'cards', 'items': [{'h': e + ' · ' + M(res[e]['costo']), 'x': res[e]['incl'],
        'li': ['Materiales y equipos ' + M(res[e]['mat']) + ', mano de obra y servicios ' + M(res[e]['mo']),
               'Falta pagar: ' + M(res[e]['falta']) + ' (con contingencia ' + M(res[e]['falta12']) + ')',
               'Filas sin precio: ' + txt(res[e]['sinp'])]} for e in E7]},
    {'t': 'h2', 'x': 'Costo por rubro y etapa'},
    {'t': 'tabla', 'csv': 'costo_por_rubro_y_etapa', 'cols': [{'n': 'Rubro'}] + [{'n': e, 'k': '$', 's': 1} for e in E7] + [{'n': 'Total', 'k': '$', 's': 1}], 'filas': rub_et, 'total': True},
    {'t': 'h2', 'x': 'Qué se compra en qué etapa (lógica constructiva)'},
    {'t': 'lista', 'items': logica},
    {'t': 'h2', 'x': 'Con qué sistema se calculó cada rubro'},
    {'t': 'tabla', 'cols': [{'n': 'Rubro'}, {'n': 'Sistema'}, {'n': 'Composición por unidad'}], 'filas': sist, 'stack': True},
    {'t': 'h2', 'x': 'Mediciones por etapa (del modelo)'},
    {'t': 'tabla', 'cols': [{'n': 'Medida'}] + [{'n': e, 'k': 'n'} for e in E7] + [{'n': 'Total', 'k': 'n'}], 'filas': med, 'stack': True},
]
P['computo'] = [
    {'t': 'h1', 'x': 'Cómputo y presupuesto, una sola lista'},
    {'t': 'p', 'x': 'Todas las filas de las 7 etapas una debajo de la otra, agrupadas por rubro, con el subtotal de cada rubro. Cada fila: cantidad de obra × consumo = cantidad de insumo, por el precio de ese insumo. Elegí una etapa para ver solo esa, o buscá un ítem.', 'c': 'mut'},
    {'t': 'aviso', 'x': 'FALTANTE (en rojo) suma $0: no tiene precio todavía. SIN VERIFICAR, SUPUESTO y ESTIMADO (en amarillo) suman con el monto que se ve, pero no tienen comercio ni fecha que los respalde.'},
    {'t': 'tabla', 'id': 'comp', 'csv': 'computo', 'cols': [{'n': 'Rubro'}, {'n': 'Etapa'}, {'n': 'Ítem'}, {'n': 'Cantidad de obra'}, {'n': 'Insumo'}, {'n': 'Precio unit.', 'k': '$'}, {'n': 'Costo', 'k': '$', 's': 1}, {'n': 'Falta pagar', 'k': '$', 's': 1}, {'n': 'Precio', 'k': 'tag'}, {'n': 'Nota y fuente'}],
     'filas': comp, 'grupo': 0, 'filtro': {'col': 1, 'n': 'Etapa'}, 'buscar': True, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Precio de cada insumo'},
    {'t': 'p', 'x': 'Un precio por insumo; todas las filas que lo usan toman este precio.', 'c': 'mut'},
    {'t': 'tabla', 'csv': 'insumos', 'cols': [{'n': 'Id'}, {'n': 'Insumo'}, {'n': 'Unidad'}, {'n': 'Precio', 'k': '$'}, {'n': 'Estado', 'k': 'tag'}, {'n': 'Fuente y fecha'}, {'n': 'Filas', 'k': 'n'}, {'n': 'Costo en la lista', 'k': '$', 's': 1}], 'filas': insumos, 'buscar': True, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Lo que ya está comprado (acopio)'},
    {'t': 'tabla', 'cols': [{'n': 'Qué'}, {'n': 'Cantidad'}, {'n': 'Dónde se usa'}, {'n': 'Sobra'}], 'filas': yac, 'stack': True},
    {'t': 'h2', 'x': 'Qué cambió al juntar las planillas'},
    {'t': 'tabla', 'cols': [{'n': 'Qué'}, {'n': 'Antes'}, {'n': 'Ahora'}, {'n': 'Por qué'}], 'filas': cambios, 'buscar': True, 'stack': True},
    {'t': 'h2', 'x': 'Reglas de la lista'},
    {'t': 'lista', 'items': reglas},
]
# 17-12-26: la pestaña de listas de compra por etapa se sacó; manda la lista única del cómputo.
P['flujo'] = [
    {'t': 'h1', 'x': 'Flujo de fondos por las 7 etapas'},
    {'t': 'p', 'x': 'Bloque A primero, una etapa detrás de la otra, a ritmo de obra. Pesos de diciembre 2026 (sin inflación), con el 12 % de contingencia. Los datos marcados SUPUESTO se cambian en la planilla y todo se recalcula.', 'c': 'mut'},
    {'t': 'kpis', 'items': [
        {'n': 'Falta pagar, con contingencia', 'v': M(fr('Costo que falta') or 0)},
        {'n': 'Termina la obra', 'v': 'mes ' + txt(fr('Mes en que termina')), 'x': fecha(fr('Fecha en que termina'))},
        {'n': 'Máximo en un mes', 'v': M(fr('Máximo que tenés') or 0), 'x': 'sin usar el alquiler'},
        {'n': 'Antes del primer alquiler', 'v': M(fr('Plata puesta antes') or 0)},
        {'n': 'Alquiler en los primeros 36 meses', 'v': M(fr('Alquiler cobrado') or 0)}]},
    {'t': 'h2', 'x': 'Calendario y costo de cada etapa'},
    {'t': 'tabla', 'csv': 'flujo_etapas', 'cols': [{'n': 'Etapa'}, {'n': 'Falta pagar', 'k': '$'}, {'n': 'Contingencia', 'k': '$'}, {'n': 'Total con contingencia', 'k': '$'}, {'n': 'Horas de cuadrilla', 'k': 'n'}, {'n': 'Meses', 'k': 'n'}, {'n': 'Mes de inicio'}, {'n': 'Mes de fin'}, {'n': 'Fecha de fin'}, {'n': 'Qué rinde'}, {'n': 'Renta por mes', 'k': '$'}], 'filas': fcal, 'stack': True},
    {'t': 'h2', 'x': 'Con un aporte fijo por mes'},
    {'t': 'p', 'x': 'Cuándo termina cada etapa si ponés un monto fijo todos los meses (' + '; '.join(re.sub(r'^Aporte por mes,\s*', '', k) + ', ' + pesos(v) for k, v in aportes) + '). Los montos se cambian en la planilla.', 'c': 'mut'},
    {'t': 'tabla', 'cols': [{'n': ''}] + [{'n': e} for e in E7], 'filas': fap, 'stack': True},
    {'t': 'h2', 'x': 'Mes a mes a ritmo de obra (primeros 36 meses)'},
    {'t': 'tabla', 'csv': 'flujo_mes_a_mes', 'cols': [{'n': 'Mes'}, {'n': 'Fecha'}, {'n': 'Gasto de obra', 'k': '$', 's': 1}, {'n': 'Alquiler cobrado', 'k': '$', 's': 1}, {'n': 'Neto a poner', 'k': '$', 's': 1}, {'n': 'Neto acumulado', 'k': '$'}, {'n': 'Etapa en obra'}], 'filas': fmes, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Datos del flujo'},
    {'t': 'tabla', 'cols': [{'n': 'Dato'}, {'n': 'Valor'}, {'n': 'De dónde sale'}], 'filas': fdat, 'stack': True},
    {'t': 'h2', 'x': 'Las 3 compras que más conviene adelantar (flujo del 14-12)'},
    {'t': 'tabla', 'cols': [{'n': 'Compra'}, {'n': 'Monto', 'k': '$', 's': 1}, {'n': 'Ahorro estimado', 'k': '$', 's': 1}], 'filas': tres, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Comprar o alquilar equipos (flujo del 14-12)'},
    {'t': 'tabla', 'cols': [{'n': 'Equipo'}, {'n': 'Cantidad'}, {'n': 'Monto', 'k': '$'}, {'n': 'Decisión'}, {'n': 'Por qué'}], 'filas': equipos, 'stack': True},
    {'t': 'h2', 'x': 'Lo que queda afuera del flujo'},
    {'t': 'lista', 'items': afuera},
]
P['estructura'] = [
    {'t': 'h1', 'x': 'Estructura y armaduras'},
    {'t': 'p', 'x': 'Planilla de armaduras por elemento (' + entre_par(F_ARM) + ') y la memoria de cálculo. ADN 420, H-25. Pesos teóricos sin desperdicio ni ataduras: sumar entre 5 y 8 %.', 'c': 'mut'},
    {'t': 'kpis', 'items': ([{'n': 'Acero adoptado (bases en A, platea en B)', 'v': txt(adopt).replace(',0', '') + ' kg'}, {'n': 'Alternativa con bases en A y B', 'v': txt(alt) + ' kg'}] if adopt is not None else
                            [{'n': x[0] + ', sin desperdicio', 'v': txt(x[6]) + ' kg'} for x in arm_res if str(x[0]).lower().startswith('total')][:1])},
    {'t': 'tabla', 'cols': [{'n': 'Hoja'}, {'n': 'Ø6', 'k': 'n'}, {'n': 'Ø8', 'k': 'n'}, {'n': 'Ø10', 'k': 'n'}, {'n': 'Ø12', 'k': 'n'}, {'n': 'Ø16', 'k': 'n'}, {'n': 'Total kg', 'k': 'n'}], 'filas': arm_res, 'stack': True},
    {'t': 'h2', 'x': 'Cambios contra la planilla V04'},
    {'t': 'lista', 'items': cambios},
    {'t': 'h2', 'x': 'Hierros elemento por elemento'},
    {'t': 'tabla', 'csv': 'armaduras', 'cols': [{'n': 'Hoja'}, {'n': 'Elemento'}, {'n': 'Nivel'}, {'n': 'Posición'}, {'n': 'Ø'}, {'n': 'Cant.', 'k': 'n'}, {'n': 'Largo m', 'k': 'n'}, {'n': 'Total m', 'k': 'n'}, {'n': 'Peso kg', 'k': 'n', 's': 1}, {'n': 'Observación'}],
     'filas': arm, 'grupo': 1, 'ocultar': [0], 'filtro': {'col': 0, 'n': 'Hoja', 'def': 'COLUMNAS', 'sinTodas': True}, 'buscar': True, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Memoria de cálculo estructural'},
    {'t': 'iframe', 'src': 'memoria.html', 'tit': 'Memoria de cálculo estructural'},
]
P['electrica'] = [
    {'t': 'h1', 'x': 'Eléctrica'},
    {'t': 'p', 'x': 'Materiales de la etapa 1 (bloque A: A1, A2 y servicios generales), la potencia por departamento y las láminas IE-01, IE-02 y el unifilar. El límite de 50 kVA de la medición en baja tensión lo cumple la etapa 1; el edificio completo lo supera y hace falta la factibilidad de EMSA.', 'c': 'mut'},
    {'t': 'kpis', 'items': [{'n': 'Materiales etapa 1 con precio', 'v': pesos(sum(r[4] for r in elmat))}, {'n': 'Ítems sin precio (FALTANTE)', 'v': str(sum(1 for r in elmat if r[5] == 'FALTANTE')) + ' de ' + str(len(elmat))}]},
    {'t': 'h2', 'x': 'Potencia'},
    {'t': 'tabla', 'cols': [{'n': 'Circuito o caso'}, {'n': 'kVA', 'k': 'n'}, {'n': 'Fuente o nota'}], 'filas': pot, 'stack': True},
    {'t': 'tabla', 'cols': [{'n': 'Caso'}, {'n': 'Usuarios de 7,04 kVA', 'k': 'n'}, {'n': 'Simultaneidad (supuesto)', 'k': 'n'}, {'n': 'Servicios generales kVA', 'k': 'n'}, {'n': 'Total kVA', 'k': 'n'}, {'n': 'Corriente por fase A', 'k': 'n'}], 'filas': pot_et, 'stack': True},
    {'t': 'lista', 'items': pot_nota},
    {'t': 'h2', 'x': 'Materiales de la etapa 1'},
    {'t': 'tabla', 'csv': 'electrica_materiales_e1', 'cols': [{'n': 'Grupo'}, {'n': 'Ítem'}, {'n': 'Cantidad'}, {'n': 'Precio unit.', 'k': '$'}, {'n': 'Subtotal', 'k': '$', 's': 1}, {'n': 'Precio', 'k': 'tag'}, {'n': 'Fuente y nota'}], 'filas': elmat, 'grupo': 0, 'buscar': True, 'stack': True, 'total': True},
    {'t': 'h2', 'x': 'Láminas'},
    {'t': 'galeria', 'items': gal['ie'][1]},
]
P['aberturas'] = [
    {'t': 'h1', 'x': 'Aberturas'},
    {'t': 'p', 'x': 'Puerta de balcón de vidrio repartido para soldar en el taller (diseño 1, ficha del 12-12): 9 aberturas de fachada de 1,90 × 2,05, dos hojas que abren hacia adentro y 3 × 4 paños por hoja.'},
    {'t': 'cards', 'items': [
        {'h': 'Por qué ángulo + T + masilla', 'li': ['Todo el rebaje del vidrio lo dan los mismos perfiles: no hay contravidrios ni piezas chicas.', 'Es la más simple para soldar uno mismo.', 'Para reponer un vidrio se saca la masilla desde adentro.']},
        {'h': 'Tres perfiles', 'li': ['Marco y hojas: ángulo 1¼" × 1/8".', 'Repartido: perfil T 3/4" × 1/8".', 'Tapajunta, vierteaguas y grampas: planchuela 1¼" × 1/8".']},
        {'h': 'Lo que falta', 'li': ['Precios: la ficha no los tiene (no se inventan).', 'Bisagras, cerrojos y herrajes de la plegadiza del fondo.', 'El tipo de vidrio: está pendiente verificar si hace falta vidrio de seguridad.']}]},
    {'t': 'galeria', 'items': [{'src': 'aberturas/a%d.jpg' % i, 'thumb': 'aberturas/a%d.jpg' % i, 'tit': t} for i, t in enumerate(['Vista desde adentro', 'Cortes horizontales: jamba y encuentro de hojas', 'Cortes verticales: umbral y dintel', 'Cómo se arma el repartido'], 1)]},
]
P['planos'] = [{'t': 'h1', 'x': 'Planos ' + ver(_jc)}, {'t': 'p', 'x': 'Vista previa de cada lámina. Tocá una para verla grande; los PDF originales están en la carpeta de planos del Drive.', 'c': 'mut'}]
for k in ('jc', 'is', 'mu'):
    if k in gal: P['planos'] += [{'t': 'h2', 'x': gal[k][0]}, {'t': 'galeria', 'items': gal[k][1]}]
P['normativa'] = [
    {'t': 'h1', 'x': 'Normativa'},
    {'t': 'p', 'x': 'Resumen del control contra el código de Posadas (zona AU2.61), del documento de normativa del proyecto.', 'c': 'mut'},
    {'t': 'h2', 'x': 'Control requisito por requisito'},
    {'t': 'tabla', 'cols': [{'n': 'Requisito'}, {'n': 'Exigido'}, {'n': 'Proyecto'}, {'n': 'Cumple', 'k': 'tag'}], 'stack': True, 'buscar': True, 'filas': [
        ['Uso', 'Residencia colectiva permitida', '15 deptos y local en PB', 'SÍ'],
        ['Tipología', 'Entre medianeras', 'Entre medianeras', 'SÍ'],
        ['Parcela mínima', '350 m², frente 10 m', '324,45 m², frente 10,30 m (lote preexistente)', 'A CONFIRMAR'],
        ['FOS', '0,70', 'unos 0,58', 'SÍ'],
        ['Suelo absorbente (FIS)', '0,15, unos 48,7 m²', 'fondo libre de unos 135 m²', 'A VERIFICAR'],
        ['Altura máxima', '13,65 m al parapeto', 'reja de la terraza a +12,28', 'SÍ'],
        ['Altura de la casilla', 'la casilla no está entre las excepciones', '+13,72, 7 cm por encima', 'NO CUMPLE'],
        ['Centro de manzana', 'libre a unos 29,6 m de la línea', 'el edificio llega a unos 18,4 m', 'SÍ'],
        ['Cocheras', '1 módulo por unidad (15 o 16)', '5 módulos', 'NO CUMPLE'],
        ['Acceso vehicular', '2,50 m o más', 'portón de 3,10', 'SÍ'],
        ['Altura entre solados', '2,70 y 2,60 libre', '2,80; libre de 2,60 a 2,63', 'A VERIFICAR'],
        ['Local principal', '10 m² con lado de 2,50', 'B3 con 9,91 m²', 'A VERIFICAR'],
        ['Iluminación y ventilación', 'según el local', 'falta la planilla local por local', 'A VERIFICAR'],
        ['Patio de aire y luz', '3,00 × 4,00 (auxiliar: lado 2,00)', 'patio del núcleo de unos 1,5 m', 'A VERIFICAR'],
        ['Escalera: alzada', '0,18 o menos', '0,175', 'SÍ'],
        ['Escalera: huella', '0,26 o más', '0,25', 'NO CUMPLE'],
        ['Escalera: ancho', '1,10', '1,10', 'SÍ'],
        ['Escalera única', 'tiene que ser de incendio, con caja y puertas', 'abre al palier y a la pasarela', 'NO CUMPLE'],
        ['Puertas de acceso', '0,90 o más', 'algunas de 0,88', 'A VERIFICAR'],
        ['Ascensor, antecámara, pararrayos', 'no se exigen con PB + 3 y 13 m', '', 'SÍ'],
        ['Residuos', 'espacio de acumulación y cestos en la vereda', 'no está dibujado', 'FALTA'],
        ['Incendio', 'proyecto aprobado por Bomberos', 'sin plano de incendio', 'FALTA'],
        ['Planta baja existente', 'regularización (registración)', 'la solicitud de 2008 no es una aprobación', 'FALTA']]},
    {'t': 'h2', 'x': 'Trámite y servicios'},
    {'t': 'lista', 'items': [
        'Por la plataforma del Colegio: visado de Urbanismo, plano de arquitectura, visado de los Colegios, instalaciones, Bomberos y aprobación.',
        'Lectura del documento: se aprueba el proyecto completo y se pide final de obra parcial para la etapa 1. Hay que confirmarlo en Obras Privadas.',
        'Estructura con memoria y estudio de suelos entre los documentos. La firma del calculista la tiene Victor y va al final.',
        'EMSA: hace falta la factibilidad de suministro (más de 4 unidades). Con más de 3 medidores va gabinete de medidores, así que ya la etapa 1 lo necesita.',
        'Potencia: la etapa 1 queda dentro del límite de 50 kVA que firma el MMO; el edificio completo lo supera.']},
]
pend = [
    ['Tanques provisorios', 'Dónde van entre la etapa 1 y la definitiva', 'DECIDIDO', 'Victor 15-12: van apoyados arriba de la losa, sin complicarlo, porque son provisorios.'],
    ['Suelo', 'No hay estudio de suelos por ahora', 'DECIDIDO', 'Victor 15-12: usar los mejores datos publicados de tierra colorada. La planilla rev1 ya los usa (platea en B, bases con suelo-cemento en A).'],
    ['Infiltración', 'Pozo o zanja; falta el ensayo de absorción', 'ABIERTO', 'Victor 15-12: la napa no se ve en varios metros. Con eso se puede dimensionar; el ensayo de absorción sigue sin hacerse.'],
    ['Flujo de fondos', 'Pasado a las 7 etapas', 'DECIDIDO', 'Está en el libro único del 15-12 (hojas FLUJO y FLUJO APORTE), con aporte de 1,5 M y de 1 M por mes.'],
    ['Firma del calculista', 'Para el permiso', 'DECIDIDO', 'Victor 15-12: la tiene y va al final.'],
    ['Planillas en un solo libro', 'Juntar los Excel en una lista larga, con los insumos aparte', 'DECIDIDO', 'Hecho el 15-12: libro único de cómputo, presupuesto y flujo. Esta página lee de ahí.'],
    ['Hierro Ø16 del tensor C05', 'No está comprado ni con precio', 'ABIERTO', 'Cotizar.'],
    ['Biodigestores', 'Faltan 2 de los 4', 'ABIERTO', 'Sin precio (FALTANTE).'],
    ['Precios faltantes', 'Puerta-ventana PV2, ventana V1, portón, vidriera, techo de madera del B, membrana y vereda', 'ABIERTO', 'Sin precio en las listas; ver la pestaña Cómputo.'],
    ['Gas', 'Caño Ø13 del modelo contra el mínimo Ø20 de Sigas', 'ABIERTO', 'Revisar la sección.'],
    ['Uniones de instalaciones', 'Uniones del modelo sin pieza real asignada', 'ABIERTO', 'Ver la planilla de uniones con pieza real.'],
    ['Vidrio de seguridad', 'Si las PV1 y barandas necesitan vidrio de seguridad', 'A VERIFICAR', ''],
    ['EMSA', 'Factibilidad de suministro para el edificio completo', 'ABIERTO', 'El edificio completo supera los 50 kVA.'],
    ['Normativa', 'Altura de la casilla, cocheras, huella de escalera, incendio', 'ABIERTO', 'Ver la pestaña Normativa.'],
]
P['pendientes'] = [
    {'t': 'h1', 'x': 'Pendientes y decisiones'},
    {'t': 'tabla', 'csv': 'pendientes', 'cols': [{'n': 'Tema'}, {'n': 'Qué falta'}, {'n': 'Estado', 'k': 'tag'}, {'n': 'Nota'}], 'filas': pend, 'buscar': True, 'stack': True},
    {'t': 'h2', 'x': 'Decisiones y supuestos del modelo 3D'},
    {'t': 'tabla', 'cols': [{'n': 'Nº'}, {'n': 'Qué se decidió o supuso'}], 'filas': dec, 'buscar': True, 'stack': True},
]
import csv
os.makedirs(os.path.join(OUT, 'datos'), exist_ok=True)
for k, bl in P.items():
    for b in bl:
        if b.get('csv'):
            with open(os.path.join(OUT, 'datos', b['csv'] + '.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
                w_ = csv.writer(fh, delimiter=';'); w_.writerow([c['n'] for c in b['cols']])
                for r in b['filas']: w_.writerow([('' if v is None else (str(v).replace('.', ',') if isinstance(v, float) else v)) for v in r])
out = {'actualizado': datetime.datetime.now().strftime('%d-%m-%Y %H:%M'), 'fuentes': fuentes, 'pestanas': P}
json.dump(out, open(os.path.join(OUT, 'datos.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', os.path.getsize(os.path.join(OUT, 'datos.json')), {k: len(v) for k, v in P.items()}, len(comp), len(compras), len(arm), len(dec))
