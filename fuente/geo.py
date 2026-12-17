"""Mallas simples para los cambios de la página (coordenadas del modelo: x frente→fondo, y costado, z arriba)."""
import math
import numpy as np

class Malla:
    def __init__(self): self.v = []; self.t = []
    def _add(self, pts, tris):
        o = len(self.v); self.v += [list(map(float, p)) for p in pts]; self.t += [[a + o, b + o, c + o] for a, b, c in tris]
    def solido(self, abajo, arriba):
        """Prisma entre dos anillos de n puntos (mismo orden, antihorario visto desde arriba)."""
        n = len(abajo); pts = list(abajo) + list(arriba); tr = []
        for k in range(1, n - 1): tr += [[0, k + 1, k], [n, n + k, n + k + 1]]
        for k in range(n):
            a, b = k, (k + 1) % n
            tr += [[a, b, n + b], [a, n + b, n + a]]
        self._add(pts, tr)
    def caja(self, x0, x1, y0, y1, z0, z1):
        ab = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        self.solido(ab, [(x, y, z1) for x, y, _ in ab])
    def barra(self, p0, p1, a, b=None, rot=0.0):
        """Barra de sección a x b (rectangular) entre p0 y p1."""
        b = a if b is None else b
        p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d); d /= L
        ref = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(d, ref); u /= np.linalg.norm(u); w = np.cross(d, u)
        c, s = math.cos(rot), math.sin(rot); u, w = c * u + s * w, -s * u + c * w
        r = [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]
        self.solido([p0 + i * u + j * w for i, j in r], [p1 + i * u + j * w for i, j in r])
    def cilindro(self, p0, p1, r, n=12):
        p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0; d /= np.linalg.norm(d)
        ref = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(d, ref); u /= np.linalg.norm(u); w = np.cross(d, u)
        ring = [r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * w) for k in range(n)]
        self.solido([p0 + q for q in ring], [p1 + q for q in ring])
    def tira(self, lado_a, lado_b, normal, e):
        """Lámina de espesor e entre dos polilíneas paralelas (mismo número de puntos)."""
        A = np.array(lado_a, float); B = np.array(lado_b, float); nrm = np.array(normal, float) * e / 2
        for k in range(len(A) - 1):
            q = [A[k], A[k + 1], B[k + 1], B[k]]
            self.solido([p - nrm for p in q], [p + nrm for p in q])
    def transformar(self, f, desde=0):
        self.v[desde:] = [list(map(float, f(np.array(p)))) for p in self.v[desde:]]
    def dict(self, cat, et, nombre):
        return {'cat': cat, 'et': et, 'nombre': nombre, 'v': [[round(c, 4) for c in p] for p in self.v], 't': self.t}

def giro_z(eje_x, eje_y, ang):
    c, s = math.cos(ang), math.sin(ang)
    def f(p):
        x, y = p[0] - eje_x, p[1] - eje_y
        return np.array([eje_x + c * x - s * y, eje_y + s * x + c * y, p[2]])
    return f
