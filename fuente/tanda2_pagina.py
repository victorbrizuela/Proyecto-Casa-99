#!/usr/bin/env python3
"""Cambios solo de la página (17-12-26, tanda 2): puertas balcón del frente semiabiertas,
toldo del local y 2 mesitas con sillas sobre la vereda (ambientación, no se computa ni va al IFC).
Uso: python3 fuente/tanda2_pagina.py fuente/cambios/2026-12-17_tanda2_pagina.json
"""
import sys, json, math
sys.path.insert(0, __import__('os').path.dirname(__file__))
from geo import Malla, giro_z

quitar, agregar = [], []

# ---------- puertas balcón del frente (ficha C99 PUERTA BALCON - DISENO 1) ----------
A = 0.03175; E = 0.0032; T = 0.019
X0, X1 = 0.053, 0.088            # plano exterior del tope y cara interior del marco
ANCHO, ALTO = 1.90, 2.05
HOJA_A, HOJA_H = 0.942, 2.035
PUERTAS = {'A': 0.65, 'B': 4.074, 'C': 7.486}          # y del borde del marco
ET = {('A', 0): 23, ('B', 0): 23, ('C', 0): 19, ('A', 1): 41, ('B', 1): 41, ('C', 1): 37,
      ('A', 2): 60, ('B', 2): 60, ('C', 2): 56}
# grados de apertura. Desde la V23 (18-12-26) la hoja de la izquierda (y menor) es paño fijo y abre solo la de la derecha,
# para poder poner la cama (corrección 10 de Victor)
APERTURA = {('A', 0): (0, 0), ('B', 0): (0, 35), ('C', 0): (0, 70),
            ('A', 1): (0, 80), ('B', 1): (0, 0), ('C', 1): (0, 30),
            ('A', 2): (0, 45), ('B', 2): (0, 0), ('C', 2): (0, 55)}

def hoja(m_acero, m_vidrio, y0, z0, pasiva, ang, eje_y):
    a0, v0 = len(m_acero.v), len(m_vidrio.v)
    y1, z1 = y0 + HOJA_A, z0 + HOJA_H
    xf0, xf1 = X0 + E, X0 + 2 * E                      # ala frontal de la hoja
    m_acero.caja(xf0, xf1, y0, y0 + A, z0, z1); m_acero.caja(xf0, xf1, y1 - A, y1, z0, z1)
    m_acero.caja(xf0, xf1, y0 + A, y1 - A, z0, z0 + A); m_acero.caja(xf0, xf1, y0 + A, y1 - A, z1 - A, z1)
    m_acero.caja(xf0, xf0 + A, y0, y0 + E, z0, z1); m_acero.caja(xf0, xf0 + A, y1 - E, y1, z0, z1)
    m_acero.caja(xf0, xf0 + A, y0, y1, z0, z0 + E); m_acero.caja(xf0, xf0 + A, y0, y1, z1 - E, z1)
    for d in (0.3214, 0.6206):                           # T verticales corridos
        yc = y0 + d
        m_acero.caja(xf1, xf1 + E, yc - T / 2, yc + T / 2, z0 + E, z1 - E)
        m_acero.caja(xf1, xf1 + T, yc - E / 2, yc + E / 2, z0 + E, z1 - E)
    for d in (0.5199, 1.0175, 1.5151):                   # T horizontales
        zc = z0 + d
        m_acero.caja(xf1, xf1 + E, y0 + E, y1 - E, zc - T / 2, zc + T / 2)
        m_acero.caja(xf1, xf1 + T, y0 + E, y1 - E, zc - E / 2, zc + E / 2)
    if pasiva:                                           # tapajunta, sobresale 15 mm hacia la activa
        m_acero.caja(X0, xf0, y0 - 0.015, y0 - 0.015 + A, z0 + 0.03, z1 - 0.03)
    m_vidrio.caja(xf1 + E, xf1 + 2 * E, y0 + 0.0255, y1 - 0.0255, z0 + 0.0255, z1 - 0.0255)
    if ang:
        f = giro_z(X1, eje_y, math.radians(ang))
        m_acero.transformar(f, a0); m_vidrio.transformar(f, v0)

for piso in range(3):
    z0 = 2.8 * (piso + 1)
    for p, y0 in PUERTAS.items():
        quitar += [{'cat': c, 'caja': [0.045, 0.095, y0 - 0.005, y0 + ANCHO + 0.005, z0 - 0.005, z0 + ALTO + 0.005]} for c in ('pv1', 'vidrio')]
        ac, vi = Malla(), Malla()
        y1 = y0 + ANCHO
        # marco: alas contra la mocheta y alas de tope (afuera)
        ac.caja(X0, X1, y0, y0 + E, z0, z0 + ALTO); ac.caja(X0, X1, y1 - E, y1, z0, z0 + ALTO)
        ac.caja(X0, X1, y0, y1, z0 + ALTO - E, z0 + ALTO); ac.caja(X0, X1, y0, y1, z0, z0 + E)
        ac.caja(X0, X0 + E, y0, y0 + A, z0, z0 + ALTO); ac.caja(X0, X0 + E, y1 - A, y1, z0, z0 + ALTO)
        ac.caja(X0, X0 + E, y0 + A, y1 - A, z0 + ALTO - A, z0 + ALTO); ac.caja(X0, X0 + E, y0 + A, y1 - A, z0, z0 + 0.03)
        ga, gp = APERTURA[(p, piso)]
        ya = y0 + E + 0.003; yp = ya + HOJA_A + 0.003
        zh = z0 + E + 0.005
        hoja(ac, vi, ya, zh, False, -ga, ya)              # activa: bisagras del lado izquierdo
        hoja(ac, vi, yp, zh, True, gp, yp + HOJA_A)       # pasiva: bisagras del lado derecho
        et = ET[(p, piso)]
        nom = f'Puerta balcón del frente {p}, {piso + 1}º piso (paño fijo y hoja a {gp}°)'
        agregar.append(ac.dict('pv1', et, nom + ' - herrería'))
        agregar.append(vi.dict('vidrio', et, nom + ' - vidrios'))

# ---------- toldo rebatible del local ----------
Y0, Y1 = 0.70, 5.75
est, lona, mesas = Malla(), Malla(), Malla()
est.caja(-0.265, -0.125, Y0, Y1, 2.40, 2.56)                        # cofre
XF, ZF = -2.62, 2.06                                               # barra de carga
pts = []
for k in range(13):
    s = k / 12; x = -0.24 + (XF + 0.24) * s
    z = 2.42 + (ZF - 2.42) * s - 0.035 * math.sin(math.pi * s)       # comba de la lona
    pts.append((x, z))
lona.tira([(x, Y0 + 0.02, z) for x, z in pts], [(x, Y1 - 0.02, z) for x, z in pts], (0, 0, 1), 0.004)
est.barra((XF - 0.02, Y0, ZF), (XF - 0.02, Y1, ZF), 0.06, 0.05)
n = 20; P = (Y1 - Y0) / n; top, bot = [], []
for k in range(n * 8 + 1):                                         # volado ondulado
    y = Y0 + (Y1 - Y0) * k / (n * 8); fr = ((y - Y0) / P) % 1.0
    top.append((XF - 0.05, y, ZF + 0.02)); bot.append((XF - 0.05, y, ZF - 0.17 - 0.06 * math.sin(math.pi * fr)))
lona.tira(top, bot, (1, 0, 0), 0.004)
for ya, dy in ((0.95, 0.35), (5.50, -0.35)):                       # brazos extensibles
    hom, cod, pun = (-0.20, ya, 2.30), (-1.40, ya + dy, 2.10), (XF + 0.02, ya, ZF - 0.05)
    est.caja(-0.135, -0.125, ya - 0.08, ya + 0.08, 2.25, 2.40)
    est.cilindro(hom, cod, 0.028); est.cilindro(cod, pun, 0.022)
    est.caja(cod[0] - 0.04, cod[0] + 0.04, cod[1] - 0.04, cod[1] + 0.04, cod[2] - 0.03, cod[2] + 0.03)
agregar.append(lona.dict('ent_toldo', 126, 'Toldo rebatible del local: lona gris oscura con volado ondulado (ambientación)'))
agregar.append(est.dict('ent_toldo_est', 126, 'Toldo rebatible del local: cofre, barra y brazos extensibles (ambientación)'))

# ---------- 2 mesitas con 2 sillas cada una ----------
def silla(m, x, y, mira):                     # mira = +1 si mira hacia y+, -1 hacia y-
    s = 0.21
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            m.cilindro((x + dx, y + dy, 0), (x + dx, y + dy, 0.45), 0.012, 8)
    m.caja(x - s, x + s, y - s, y + s, 0.45, 0.48)
    yb = y - mira * 0.19
    for dx in (-0.18, 0.18): m.cilindro((x + dx, yb, 0.48), (x + dx, yb, 0.85), 0.012, 8)
    m.caja(x - s, x + s, yb - 0.012, yb + 0.012, 0.66, 0.85)
for yc in (1.65, 3.95):
    xc = -1.30
    mesas.cilindro((xc, yc, 0), (xc, yc, 0.02), 0.22, 20)
    mesas.cilindro((xc, yc, 0.02), (xc, yc, 0.72), 0.03, 10)
    mesas.cilindro((xc, yc, 0.72), (xc, yc, 0.75), 0.32, 24)
    silla(mesas, xc, yc - 0.55, +1); silla(mesas, xc, yc + 0.55, -1)
agregar.append(mesas.dict('ent_mesas', 126, '2 mesitas con 2 sillas cada una en la vereda del local (ambientación)'))

json.dump({'quitar': quitar, 'agregar': agregar}, open(sys.argv[1], 'w'), separators=(',', ':'))
print(len(quitar), 'cajas a quitar,', len(agregar), 'mallas')
