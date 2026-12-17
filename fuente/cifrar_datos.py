#!/usr/bin/env python3
"""Cifra las pestañas con precios de datos.json (AES-GCM, clave derivada con PBKDF2-SHA256).
La página las pide con la contraseña y las descifra en el navegador. La contraseña no se guarda en ningún archivo:
se pasa en la variable de entorno C99_CLAVE.
Uso: C99_CLAVE=... python3 fuente/cifrar_datos.py datos_completo.json datos.json
"""
import sys, os, json, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

PRIVADAS = ['etapas', 'computo', 'compras', 'flujo', 'electrica']
ITER = 250000
clave = os.environ.get('C99_CLAVE')
if not clave: sys.exit('Falta la variable C99_CLAVE con la contraseña.')
D = json.load(open(sys.argv[1], encoding='utf-8'))
priv = {k: D['pestanas'].pop(k) for k in PRIVADAS if k in D['pestanas']}
sal, iv = os.urandom(16), os.urandom(12)
k = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=ITER).derive(clave.encode('utf-8'))
ct = AESGCM(k).encrypt(iv, json.dumps(priv, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), None)
b = lambda x: base64.b64encode(x).decode()
D['privadas'] = list(priv)
D['cifrado'] = {'kdf': 'PBKDF2-SHA256', 'iter': ITER, 'sal': b(sal), 'iv': b(iv), 'datos': b(ct)}
json.dump(D, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('cifradas:', list(priv), 'bytes:', len(ct))
