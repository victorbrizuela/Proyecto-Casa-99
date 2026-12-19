#!/usr/bin/env python3
"""Pestaña Planos: vistas previas de las láminas vigentes.

Lee una copia de la carpeta PDF del Drive, donde rige un solo juego con nombre simple:
  CASA 99 - JUEGO COMPLETO n de m.pdf   (00, AR, ES, IS, IG, IE y ET)
  CASA 99 - SANITARIAS n de m.pdf       (IS-01 a IS-08)
  CASA 99 - MUNICIPAL ETAPA 1.pdf       (M-00 a M-05; la carátula M-00 tiene los datos del lote y no se publica)
Escribe planos/<juego>-NN.jpg y su miniatura t-..., y solo rehace un juego si cambió su PDF (planos/origen.json).

Uso solo (no hace falta correr datos.py ni la contraseña de las pestañas cifradas; Planos no está cifrada):
  python3 -I fuente/planos.py CARPETA_PDF [CARPETA_DE_LA_PAGINA]
datos.py usa la misma función pestana(), así hay una sola forma de armar la pestaña.
Necesita pdfunite, pdftoppm, pdfinfo y pdftotext (poppler) y convert (ImageMagick).
"""
import sys, os, re, glob, json, subprocess, tempfile, datetime

# Nombres de las láminas en el orden del índice 00 (los PDF del CAD no traen texto).
JC = ['00 · Carátula e índice', 'AR-01 · Muros: planta tipo', 'AR-02 · Muros: planta baja', 'AR-03 · Cortes A-A y B-B',
      'AR-04 · Fachada de frente', 'AR-05 · Planta de techos', 'ES-01 · Fundaciones, encadenado y columnas', 'ES-02 · Losa tipo: vigas y viguetas',
      'IS-01 · Desagües cloacales y ventilación 1:50', 'IS-02 · Desagües cloacales y ventilación 1:20', 'IS-03 · Agua fría y caliente 1:50',
      'IS-04 · Agua fría y caliente 1:20', 'IS-05 · Planta baja: cloacal, biodigestores y pozo', 'IS-06 · Vistas de los núcleos B1 y B2',
      'IS-07 · Vistas de los núcleos A1 y A2', 'IS-08 · Losa tipo: pases sanitarios', 'IG-01 · Gas envasado (solo cocina)',
      'IG-02 · Gas envasado: gabinetes de garrafas', 'IE-01 · Instalación eléctrica', 'IE-02 · Losa tipo: instalación eléctrica', 'ET-01 · Etapas de obra']
NOMBRES = {'jc': JC, 'is': JC[8:16],
           'mu': ['M-00 · Carátula', 'M-01 · Planta baja', 'M-02 · Planta 1º piso, bloque A', 'M-03 · Techo provisorio +5,60, bloque A',
                  'M-04 · Corte A-A', 'M-05 · Fachada de frente hasta +5,60']}
TITULOS = {'jc': 'Juego completo de láminas (arquitectura, estructura e instalaciones)',
           'is': 'Láminas sanitarias (IS-01 a IS-08)',
           'mu': 'Juego municipal etapa 1 (M-01 a M-05; la carátula M-00 no se publica)'}


def unir(carpeta, nombre):
    """Une 'CASA 99 - <nombre> n de m.pdf' en un PDF temporal (o devuelve el único archivo)."""
    c = glob.glob(os.path.join(carpeta, 'CASA 99 - %s * de *.pdf' % nombre))
    c = sorted(c, key=lambda f: int(re.search(r' (\d+) de \d+', os.path.basename(f)).group(1)))
    if not c:
        u = os.path.join(carpeta, 'CASA 99 - %s.pdf' % nombre)
        return u if os.path.exists(u) else None
    u = os.path.join(tempfile.gettempdir(), 'CASA 99 - %s (partes unidas).pdf' % nombre)
    subprocess.run(['pdfunite'] + c + [u] if len(c) > 1 else ['cp', c[0], u], check=True)
    os.utime(u, (max(os.path.getmtime(f) for f in c),) * 2)
    return u


def vistas(k, f, out):
    """Imágenes de un PDF en out/planos, solo si cambió desde la última vez."""
    d = os.path.join(out, 'planos'); os.makedirs(d, exist_ok=True)
    stf = os.path.join(d, 'origen.json')
    st = json.load(open(stf)) if os.path.exists(stf) else {}
    firma = os.path.basename(f) + '|' + str(int(os.path.getmtime(f)))
    if st.get(k) == firma: return
    for v in glob.glob(os.path.join(d, k + '-*.jpg')) + glob.glob(os.path.join(d, 't-' + k + '-*.jpg')): os.remove(v)
    subprocess.run(['pdftoppm', '-jpeg', '-jpegopt', 'quality=72', '-r', '90', f, os.path.join(d, k)], check=True)
    for v in glob.glob(os.path.join(d, k + '-*.jpg')):
        subprocess.run(['convert', v, '-resize', '420x', '-quality', '70', os.path.join(d, 't-' + os.path.basename(v))], check=True)
    st[k] = firma
    json.dump(st, open(stf, 'w'), indent=1)


def laminas(k, f, out):
    """Lista de la galería: nombre de la lámina por su texto o, si no trae texto, por el orden del índice."""
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', f], capture_output=True, text=True).stdout).group(1))
    nom = NOMBRES.get(k, [])
    its = []
    for i in range(1, n + 1):
        t = subprocess.run(['pdftotext', '-f', str(i), '-l', str(i), '-layout', f, '-'], capture_output=True, text=True).stdout
        cods = re.findall(r'\b((?:M|AR|ES|IS|IE|IG|ET)-\d{2})\b', t)
        desc = cods[0] if cods else (nom[i - 1] if len(nom) == n else '')
        nn = len(str(n))
        its.append({'src': 'planos/%s-%s.jpg' % (k, str(i).zfill(nn)), 'thumb': 'planos/t-%s-%s.jpg' % (k, str(i).zfill(nn)),
                    'tit': 'Lámina %d' % i + (' · ' + desc if desc else '')})
    if k == 'mu':   # la carátula M-00 no se publica
        for v in (its[0]['src'], its[0]['thumb']):
            if os.path.exists(os.path.join(out, v)): os.remove(os.path.join(out, v))
        its = its[1:]
    return its


def pestana(carpeta, out):
    """Devuelve (bloques de la pestaña Planos, PDF usados)."""
    juegos = [(k, unir(carpeta, n)) for k, n in (('jc', 'JUEGO COMPLETO'), ('is', 'SANITARIAS'), ('mu', 'MUNICIPAL ETAPA 1'))]
    juegos = [(k, f) for k, f in juegos if f]
    if not juegos: sys.exit('No hay PDF de planos en ' + carpeta)
    fecha = datetime.datetime.fromtimestamp(max(os.path.getmtime(f) for _, f in juegos)).strftime('%d-%m-%y')
    B = [{'t': 'h1', 'x': 'Planos ' + fecha},
         {'t': 'p', 'x': 'Vista previa de cada lámina. Tocá una para verla grande; los PDF originales están en la carpeta de planos del Drive.', 'c': 'mut'}]
    for k, f in juegos:
        vistas(k, f, out)
        B += [{'t': 'h2', 'x': TITULOS[k]}, {'t': 'galeria', 'items': laminas(k, f, out)}]
    # imágenes de juegos que ya no existen (por ejemplo, los del CAD del 19-12 de otra serie)
    vivos = {k for k, _ in juegos} | {'ie'}
    for v in glob.glob(os.path.join(out, 'planos', '*.jpg')):
        b = os.path.basename(v); b = b[2:] if b.startswith('t-') else b
        if b.split('-')[0] not in vivos: os.remove(v)
    return B, [f for _, f in juegos]


if __name__ == '__main__':
    carpeta = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    B, usados = pestana(carpeta, out)
    fd = os.path.join(out, 'datos.json')
    D = json.load(open(fd, encoding='utf-8'))
    D['pestanas']['planos'] = B
    D['fuentes'] = [x for x in D.get('fuentes', []) if 'PLANOS' not in x and 'JUEGO COMPLETO' not in x and 'SANITARIAS' not in x and 'MUNICIPAL' not in x] + \
                   [os.path.basename(f) + ' (' + datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%d-%m %H:%M') + ')' for f in usados]
    json.dump(D, open(fd, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('Planos:', sum(len(b['items']) for b in B if b['t'] == 'galeria'), 'láminas')
