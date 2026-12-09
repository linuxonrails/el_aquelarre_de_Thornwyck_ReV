#!/usr/bin/env python3
"""
Generador de pegatinas identificativas: nombre y cargo centrados, seis por página A4.

Uso:
    python generar_pegatinas.py [pegatinas.txt] [-o pegatinas.pdf] [--sin-lineas]

El fichero tiene una pegatina por línea, en el formato de los títulos de las fichas:
    Nombre, cargo
Lo que va tras la primera coma es el cargo (opcional), que se imprime en la
segunda línea de la pegatina. Cada texto ocupa una línea. Las líneas vacías y las que
empiezan por # se ignoran.

Requisitos:  pip install reportlab
"""

import argparse
import os
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

COLUMNAS = 2
FILAS = 3
MARGEN_PAGINA = 5 * mm    # zona que muchas impresoras no imprimen
MARGEN_PEGATINA = 8 * mm  # aire entre el texto y el borde de la pegatina

TAM_NOMBRE = 38
TAM_CARGO = 20
TAM_MINIMO = 15
SEPARACION = 6 * mm       # entre el nombre y el cargo

COLOR_TEXTO = HexColor("#2b2118")
COLOR_LINEAS = HexColor("#bbbbbb")

FUENTE = "SpecialElite"
RUTA_FUENTE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "SpecialElite-Regular.ttf")


def leer_pegatinas(ruta):
    pegatinas = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            nombre, _, cargo = linea.partition(",")
            cargo = cargo.strip()
            pegatinas.append((nombre.strip(), cargo[:1].upper() + cargo[1:]))
    return pegatinas


def ajustar(texto, tam, ancho):
    """Reduce el tamaño hasta que el texto quepa en una línea."""
    while tam > TAM_MINIMO and stringWidth(texto, FUENTE, tam) > ancho:
        tam -= 1
    return tam


def dibujar_pegatina(c, x, y, ancho, alto, nombre, cargo):
    ancho_texto = ancho - 2 * MARGEN_PEGATINA
    tam_nombre = ajustar(nombre, TAM_NOMBRE, ancho_texto)
    tam_cargo = ajustar(cargo, TAM_CARGO, ancho_texto)

    total = tam_nombre + (SEPARACION + tam_cargo if cargo else 0)
    centro = x + ancho / 2
    base = y + (alto + total) / 2 - tam_nombre
    c.setFillColor(COLOR_TEXTO)
    c.setFont(FUENTE, tam_nombre)
    c.drawCentredString(centro, base, nombre)
    if cargo:
        c.setFont(FUENTE, tam_cargo)
        c.drawCentredString(centro, base - SEPARACION - tam_cargo, cargo)


def generar(pegatinas, salida, lineas=True):
    pdfmetrics.registerFont(TTFont(FUENTE, RUTA_FUENTE))
    ancho_pag, alto_pag = A4
    ancho = (ancho_pag - 2 * MARGEN_PAGINA) / COLUMNAS
    alto = (alto_pag - 2 * MARGEN_PAGINA) / FILAS
    por_pagina = COLUMNAS * FILAS

    c = canvas.Canvas(salida, pagesize=A4)
    c.setTitle("Pegatinas — El Aquelarre de Thornwyck")
    for i, (nombre, cargo) in enumerate(pegatinas):
        hueco = i % por_pagina
        if i and hueco == 0:
            c.showPage()
        x = MARGEN_PAGINA + (hueco % COLUMNAS) * ancho
        y = alto_pag - MARGEN_PAGINA - (hueco // COLUMNAS + 1) * alto
        if lineas:
            c.setStrokeColor(COLOR_LINEAS)
            c.setLineWidth(0.5)
            c.rect(x, y, ancho, alto)
        dibujar_pegatina(c, x, y, ancho, alto, nombre, cargo)
    c.save()


def main():
    p = argparse.ArgumentParser(description="Genera pegatinas de nombre y cargo, seis por página.")
    p.add_argument("fichero", nargs="?", default="pegatinas.txt",
                   help="una pegatina por línea: «Nombre, cargo»")
    p.add_argument("-o", "--salida", default="pegatinas.pdf")
    p.add_argument("--sin-lineas", action="store_true",
                   help="no dibuja las líneas de corte (para hojas ya troqueladas)")
    args = p.parse_args()

    pegatinas = leer_pegatinas(args.fichero)
    if not pegatinas:
        sys.exit(f"No hay nombres en {args.fichero}")
    generar(pegatinas, args.salida, not args.sin_lineas)
    print(f"{args.salida}: {len(pegatinas)} pegatinas")


if __name__ == "__main__":
    main()
