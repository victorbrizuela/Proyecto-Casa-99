#!/usr/bin/env python3
"""Arma index.html: toma de la página publicada (index_orig.html) las categorías, niveles,
el código de carga del modelo y los pasos de obra, y los mete en plantilla.html junto con doc.js.
Uso: python3 armar.py index_publicado.html salida.html"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
src = open(sys.argv[1], encoding='utf-8').read().split('\n')
def linea(pref):
    for l in src:
        if l.startswith(pref): return l
    raise SystemExit('no encontré ' + pref)
def bloque(desde, hasta):
    i = next(n for n, l in enumerate(src) if l.startswith(desde))
    j = next(n for n, l in enumerate(src) if n > i and l.startswith(hasta))
    return '\n'.join(src[i:j])
p = open(os.path.join(D, 'plantilla.html'), encoding='utf-8').read()
rep = {
    '/*__MCATS__*/': linea('const M='),
    '/*__NIV__*/': linea('const NIV='),
    '/*__CARGA__*/': bloque('// texturas dibujadas', 'const carga='),
    '/*__ETAPAS__*/': linea('const ETAPAS='),
    '/*__TEXTOETAPA__*/': bloque('function textoEtapa', 'let ET1COL'),
    '/*__DOCJS__*/': open(os.path.join(D, 'doc.js'), encoding='utf-8').read(),
}
for k, v in rep.items():
    assert k in p, k
    p = p.replace(k, v)
open(sys.argv[2], 'w', encoding='utf-8').write(p)
print('ok', len(p))
