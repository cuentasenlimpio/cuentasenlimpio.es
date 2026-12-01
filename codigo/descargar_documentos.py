#!/usr/bin/env python3
"""Documentos de promesas (programas y acuerdos de cada legislatura): descarga y comprobación.

Catálogos: datos/promesas/documentos.json (XV, ficheros en <CUENTAS_DATOS>/promesas/) y
datos/promesas/leg16/documentos.json (XVI, en <CUENTAS_DATOS>/promesas/leg16/). Cada documento de un catálogo se descarga de su captura en el Internet Archive (la versión «cruda»,
sin la barra del archivo) y se comprueba que su huella sha256 es la anotada al verificarlo. Si coincide, se guarda en
<CUENTAS_DATOS>/promesas/; si no, el script falla y dice cuál: el documento ya no es el que se verificó.

Los que ya están guardados con la huella buena no se vuelven a descargar.

Uso:  python3 datos/descargar_documentos.py
"""
import gzip
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.request

CODIGO = pathlib.Path(__file__).resolve().parent
AQUI = pathlib.Path(os.environ.get("CUENTAS_DATOS") or CODIGO)
# (catálogo, carpeta de destino): la XV se queda donde estaba para no mover lo ya guardado
CATALOGOS = [
    (CODIGO / "promesas" / "documentos.json", AQUI / "promesas"),
    (CODIGO / "promesas" / "leg16" / "documentos.json", AQUI / "promesas" / "leg16"),
]


def bajar(url):
    peticion = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (cuentas en limpio)", "Accept-Language": "es-ES,es;q=0.9"})
    with urllib.request.urlopen(peticion, timeout=180) as r:
        cuerpo = r.read()
        # El Internet Archive sirve algunas capturas comprimidas (Content-Encoding: gzip) y urllib no las descomprime
        if r.headers.get("Content-Encoding", "").lower() == "gzip":
            cuerpo = gzip.decompress(cuerpo)
        return cuerpo


def main():
    fallos = []
    total = 0
    for catalogo_ruta, destino in CATALOGOS:
        if not catalogo_ruta.exists():
            continue
        catalogo = json.loads(catalogo_ruta.read_text())
        destino.mkdir(parents=True, exist_ok=True)
        print(f"— {catalogo['legislatura']} Legislatura: {len(catalogo['documentos'])} documentos")
        total += len(catalogo["documentos"])
        for d in catalogo["documentos"]:
            fichero = destino / d["fichero"]
            if fichero.exists() and hashlib.sha256(fichero.read_bytes()).hexdigest() == d["sha256"]:
                print(f"{d['id']:28} ya guardado")
                continue
            try:
                # Sin captura en el Internet Archive (p. ej. un PDF demasiado grande para capturarlo), del original
                cuerpo = bajar(d["archivo_crudo"] or d["original"])
            except Exception as e:  # noqa: BLE001 — se informa y se sigue con los demás
                fallos.append(f"{catalogo['legislatura']} {d['id']}: no se pudo descargar ({e})")
                continue
            huella = hashlib.sha256(cuerpo).hexdigest()
            if huella != d["sha256"]:
                fallos.append(f"{catalogo['legislatura']} {d['id']}: la huella no coincide ({huella[:12]} en lugar de {d['sha256'][:12]})")
                continue
            fichero.write_bytes(cuerpo)
            print(f"{d['id']:28} descargado y comprobado ({len(cuerpo):,} B)")
            time.sleep(1)
    if fallos:
        print("\n".join(fallos), file=sys.stderr)
        sys.exit(1)
    print(f"{total} documentos, todos con la huella verificada")

if __name__ == "__main__":
    main()
