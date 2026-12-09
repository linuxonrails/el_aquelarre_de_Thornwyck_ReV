#!/usr/bin/env python3
"""
Genera los *_cambios.pdf: solo lo que hay que volver a imprimir desde la
versión impresa (la etiqueta de git «impreso»).

- Cartas: compara cartas.yaml (y las imágenes que usa cada carta) con el de la
  etiqueta y genera cartas_cambios.pdf solo con las cartas nuevas o cambiadas,
  a doble cara como siempre.
- Resto de PDF: compara página a página (renderizadas, sin el pie con el número
  de página) el PDF actual con el de la etiqueta y genera <nombre>_cambios.pdf
  solo con las páginas nuevas o cambiadas.

Usa los PDF tal como están: regenera antes los que hayan cambiado (make_all.sh
llama a este script al final). Requiere git, pdftoppm y qpdf.

Uso: python3 generar_cambios.py [--base impreso]
"""

import argparse
import collections
import difflib
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import yaml

DIR = os.path.dirname(os.path.abspath(__file__))
DOCUMENTOS = [
    "El Aquelarre de Thornwyck — Partida de misterio.pdf",
    "fichas_personajes.pdf",
    "para_todos_los_jugadores.pdf",
    "quien_es_quien.pdf",
    "Resolucion.pdf",
    "chronicle_thornwyck_19_septiembre_1940.pdf",
    "Objetivos.pdf",
    "pegatinas.pdf",
]
PIE = 0.05  # fracción inferior de la página que se ignora (número de página)


def git_bytes(base, ruta):
    r = subprocess.run(["git", "show", f"{base}:{ruta}"], cwd=DIR,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def salida_cambios(pdf):
    return os.path.splitext(pdf)[0] + "_cambios.pdf"


def borrar(ruta):
    if os.path.exists(os.path.join(DIR, ruta)):
        os.remove(os.path.join(DIR, ruta))


# --------------------------------------------------------------------------
# Cartas
# --------------------------------------------------------------------------

# Versiones de generar_cartas.py posteriores a lo impreso cuyo efecto ya
# recoge la huella de cada carta (no obligan a reimprimirlas todas):
# - negrita del título del anverso en rojo oscuro y subrayada.
GENERADORES_CONTABILIZADOS = {
    "9696a6bc4174b4ea3a3be05833a4cc5a5cca187b",
}


def huella_cartas(datos, leer_imagen, impreso=False):
    """Una huella por carta: su contenido final (con el lugar resuelto) y el
    de las imágenes que usa. Con impreso=False incluye también los efectos
    de los cambios de generar_cartas.py posteriores a lo impreso."""
    lugares = datos.get("lugares") or {}
    cfg = datos.get("config") or {}
    huellas = []
    for carta in datos.get("cartas") or []:
        lugar = lugares.get(carta.get("lugar")) or {}
        imagenes = [lugar.get("imagen"), carta.get("icono_anverso"),
                    (carta.get("anverso") or {}).get("imagen"),
                    None if carta.get("sin_logo") else cfg.get("logo")]
        hashes = {}
        for img in filter(None, imagenes):
            contenido = leer_imagen(img)
            hashes[img] = hashlib.sha1(contenido).hexdigest() if contenido else None
        datos_h = {"carta": carta, "lugar": lugar, "img": hashes}
        titulo_anv = (carta.get("anverso") or {}).get("titulo") or lugar.get("titulo")
        if not impreso and "**" in str(titulo_anv or ""):
            datos_h["negrita_anverso"] = "rojo_subrayado"
        h = json.dumps(datos_h, sort_keys=True, ensure_ascii=False)
        for _ in range(int(carta.get("copias", 1))):
            huellas.append(h)
    return huellas


def nombre_carta(carta):
    rev = carta.get("reverso") or {}
    anv = carta.get("anverso") or {}
    t = rev.get("titulo") or anv.get("subtitulo") or anv.get("titulo") or "?"
    return " ".join(t.split())


def cambios_cartas(base):
    viejo_txt = git_bytes(base, "cartas.yaml")
    with open(os.path.join(DIR, "cartas.yaml"), encoding="utf-8") as f:
        nuevo = yaml.safe_load(f)
    viejo = yaml.safe_load(viejo_txt) if viejo_txt else {}

    def img_nueva(r):
        p = os.path.join(DIR, r)
        return open(p, "rb").read() if os.path.exists(p) else None

    salida = "cartas_cambios.pdf"
    generador = open(os.path.join(DIR, "generar_cartas.py"), "rb").read()
    todo = (viejo.get("config") != nuevo.get("config")
            or (git_bytes(base, "generar_cartas.py") != generador
                and hashlib.sha1(generador).hexdigest()
                not in GENERADORES_CONTABILIZADOS))
    if todo:
        print("  ¡Cambió la configuración o generar_cartas.py: hay que "
              "reimprimir TODAS las cartas!")

    h_viejas = collections.Counter(
        huella_cartas(viejo, lambda r: git_bytes(base, r), impreso=True))
    h_nuevas = huella_cartas(nuevo, img_nueva)
    # Cartas expandidas por copias, en el mismo orden que las huellas
    cartas = [c for c in nuevo.get("cartas") or []
              for _ in range(int(c.get("copias", 1)))]

    restantes = h_viejas.copy()
    cambiadas = []
    for carta, h in zip(cartas, h_nuevas):
        if restantes[h] > 0 and not todo:
            restantes[h] -= 1
        else:
            cambiadas.append(carta)

    retiradas = sum(restantes.values()) if not todo else 0
    if not cambiadas:
        borrar(salida)
        print("  cartas: sin cambios")
    else:
        sys.path.insert(0, DIR)
        import generar_cartas
        tmp = os.path.join(DIR, ".cartas_cambios.yaml")
        datos = dict(nuevo)
        datos["cartas"] = [dict(c, copias=1) for c in cambiadas]
        with open(tmp, "w", encoding="utf-8") as f:
            yaml.safe_dump(datos, f, allow_unicode=True, sort_keys=False)
        try:
            generar_cartas.generar(tmp, os.path.join(DIR, salida))
        finally:
            os.remove(tmp)
        print(f"  cartas: {len(cambiadas)} nueva(s) o cambiada(s) → {salida}")
        for c in cambiadas:
            print(f"    - {c.get('lugar', 'tapa')}: {nombre_carta(c)}")
    if retiradas:
        print(f"  cartas: {retiradas} carta(s) impresa(s) ya no existen o han "
              "cambiado: retira la versión vieja de los mazos.")


# --------------------------------------------------------------------------
# Documentos
# --------------------------------------------------------------------------

def huellas_paginas(pdf, tmpdir, prefijo):
    """Huella de cada página renderizada en gris, sin la franja del pie."""
    subprocess.run(["pdftoppm", "-r", "40", "-gray", pdf,
                    os.path.join(tmpdir, prefijo)], check=True)
    ficheros = sorted(f for f in os.listdir(tmpdir)
                      if f.startswith(prefijo + "-"))
    huellas = []
    for f in ficheros:
        datos = open(os.path.join(tmpdir, f), "rb").read()
        # PGM: cabecera «P5\nW H\n255\n» y luego los píxeles
        partes = datos.split(b"\n", 3)
        w, h = map(int, partes[1].split())
        pix = partes[3]
        alto = h - int(h * PIE)
        huellas.append(hashlib.sha1(pix[:w * alto]).hexdigest())
    return huellas


def cambios_documento(base, pdf):
    salida = salida_cambios(pdf)
    ruta = os.path.join(DIR, pdf)
    if not os.path.exists(ruta):
        return
    viejo = git_bytes(base, pdf)
    with tempfile.TemporaryDirectory() as tmp:
        h_nuevas = huellas_paginas(ruta, tmp, "n")
        if viejo:
            ruta_vieja = os.path.join(tmp, "viejo.pdf")
            open(ruta_vieja, "wb").write(viejo)
            h_viejas = huellas_paginas(ruta_vieja, tmp, "v")
        else:
            h_viejas = []
    sm = difflib.SequenceMatcher(None, h_viejas, h_nuevas, autojunk=False)
    paginas = [j + 1 for op, _, _, j1, j2 in sm.get_opcodes()
               if op in ("replace", "insert") for j in range(j1, j2)]
    sobran = sum(i2 - i1 for op, i1, i2, _, _ in sm.get_opcodes()
                 if op == "delete")
    if not paginas:
        borrar(salida)
        print(f"  {pdf}: sin cambios" +
              (f" (sobran {sobran} página(s) impresa(s))" if sobran else ""))
        return
    subprocess.run(["qpdf", "--empty", "--pages", ruta,
                    ",".join(map(str, paginas)), "--", os.path.join(DIR, salida)],
                   check=True)
    print(f"  {pdf}: páginas {', '.join(map(str, paginas))} de {len(h_nuevas)} "
          f"(antes {len(h_viejas)}) → {salida}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--base", default="impreso",
                    help="etiqueta o commit de la versión impresa")
    args = ap.parse_args()
    if subprocess.run(["git", "rev-parse", "-q", "--verify", args.base],
                      cwd=DIR, capture_output=True).returncode:
        sys.exit(f"Error: no existe la etiqueta «{args.base}» en git.")
    print(f"· Cambios para reimprimir desde «{args.base}»...")
    cambios_cartas(args.base)
    for pdf in DOCUMENTOS:
        cambios_documento(args.base, pdf)


if __name__ == "__main__":
    main()
