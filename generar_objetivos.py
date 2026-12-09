#!/usr/bin/env python3
"""
Genera la hoja de objetivos de las acciones finales: una casilla por personaje,
en el orden de actuación, con líneas de corte como las pegatinas, para anotar
en ella el objetivo de la acción final. Cuatro casillas por página A4, a todo el ancho.

Uso:
    python generar_objetivos.py [objetivos.txt] [-o Objetivos.pdf] [--sin-lineas]

Formato del fichero, una casilla por línea:
    orden; Nombre, cargo; acción final
Las líneas vacías y las que empiezan por # se ignoran.

Requisitos:  pip install reportlab
"""

import argparse
import sys

sys.dont_write_bytecode = True  # no dejar __pycache__ al importar generar_pegatinas

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from generar_pegatinas import (COLOR_LINEAS, COLOR_TEXTO, FUENTE, MARGEN_PAGINA,
                               MARGEN_PEGATINA, RUTA_FUENTE)

COLUMNAS = 1
FILAS = 4
TAM_ORDEN = 32
TAM_NOMBRE = 27
TAM_CARGO = 15
TAM_ACCION = 17.5
TAM_OBJETIVO = 17
TAM_MINIMO = 8
RENGLONES = 1             # renglones para escribir el objetivo
LINEAS_ACCION = 4         # espacio reservado para la acción final
INTERLINEA = 9 * mm
MARGEN_LATERAL = 6 * mm   # algo menos que el de las pegatinas, para que quepa la acción final


def ajustar(texto, tam, ancho):
    """Reduce el tamaño hasta que el texto quepa en una línea."""
    while tam > TAM_MINIMO and pdfmetrics.stringWidth(texto, FUENTE, tam) > ancho:
        tam -= 0.5
    return tam


def negrita(c, x, y, texto, tam):
    """Negrita simulada (Special Elite no tiene negrita): relleno y contorno."""
    t = c.beginText(x, y)
    t.setFont(FUENTE, tam)
    t.setTextRenderMode(2)
    c.setStrokeColor(COLOR_TEXTO)
    c.setLineWidth(0.5)
    t.textOut(texto)
    t.setTextRenderMode(0)
    c.drawText(t)


def leer(ruta):
    casillas = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            orden, persona, accion = [t.strip() for t in linea.split(";", 2)]
            nombre, _, cargo = persona.partition(",")
            cargo = cargo.strip()
            casillas.append((orden, nombre.strip(), cargo[:1].upper() + cargo[1:], accion))
    return casillas


def dibujar(c, x, y, ancho, alto, orden, nombre, cargo, accion):
    m = MARGEN_PEGATINA
    izq, der = x + MARGEN_LATERAL, x + ancho - MARGEN_LATERAL
    ancho_texto = der - izq
    arriba = y + alto - m
    c.setFillColor(COLOR_TEXTO)

    # Orden, nombre y cargo en la primera línea
    c.setFont(FUENTE, TAM_ORDEN)
    base = arriba - TAM_ORDEN * 0.8
    c.drawString(izq, base, orden)
    x_nombre = izq + pdfmetrics.stringWidth(orden + " ", FUENTE, TAM_ORDEN)
    c.setFont(FUENTE, TAM_NOMBRE)
    c.drawString(x_nombre, base, nombre)
    x_cargo = x_nombre + pdfmetrics.stringWidth(nombre + "  ", FUENTE, TAM_NOMBRE)
    c.setFont(FUENTE, ajustar(f"({cargo})", TAM_CARGO, der - x_cargo))
    c.drawString(x_cargo, base, f"({cargo})")

    # Acción final, en hasta LINEAS_ACCION líneas (siempre ocupa ese espacio)
    texto = f"Acción final: {accion}"
    tam = TAM_ACCION
    lineas = simpleSplit(texto, FUENTE, tam, ancho_texto)
    while len(lineas) > LINEAS_ACCION and tam > TAM_MINIMO:
        tam -= 0.5
        lineas = simpleSplit(texto, FUENTE, tam, ancho_texto)
    c.setFont(FUENTE, tam)
    base -= TAM_ACCION + 4 * mm
    prefijo = "Acción final: "
    for n, linea in enumerate(lineas):
        y_linea = base - n * (TAM_ACCION + 5)
        if n == 0 and linea.startswith(prefijo.strip()):
            negrita(c, izq, y_linea, prefijo.strip(), tam)
            linea = linea[len(prefijo.strip()):]
            c.drawString(izq + pdfmetrics.stringWidth(prefijo.strip(), FUENTE, tam), y_linea, linea)
        else:
            c.drawString(izq, y_linea, linea)
    base -= (LINEAS_ACCION - 1) * (TAM_ACCION + 5)

    # Objetivo, con varios renglones para escribir
    c.setFont(FUENTE, TAM_OBJETIVO)
    base -= TAM_OBJETIVO + 9 * mm
    c.drawString(izq, base, "Objetivo:")
    c.setStrokeColor(COLOR_TEXTO)
    c.setLineWidth(0.6)
    inicio = izq + pdfmetrics.stringWidth("Objetivo: ", FUENTE, TAM_OBJETIVO)
    for r in range(RENGLONES):
        c.line(inicio if r == 0 else izq, base - 1 - r * INTERLINEA, der, base - 1 - r * INTERLINEA)


def generar(casillas, salida, lineas=True):
    pdfmetrics.registerFont(TTFont(FUENTE, RUTA_FUENTE))
    ancho_pag, alto_pag = A4
    ancho = (ancho_pag - 2 * MARGEN_PAGINA) / COLUMNAS
    alto = (alto_pag - 2 * MARGEN_PAGINA) / FILAS
    por_pagina = COLUMNAS * FILAS

    c = canvas.Canvas(salida, pagesize=A4)
    c.setTitle("Objetivos de las acciones finales — El Aquelarre de Thornwyck")
    for i, casilla in enumerate(casillas):
        hueco = i % por_pagina
        if i and hueco == 0:
            c.showPage()
        x = MARGEN_PAGINA + (hueco % COLUMNAS) * ancho
        y = alto_pag - MARGEN_PAGINA - (hueco // COLUMNAS + 1) * alto
        if lineas:
            c.setStrokeColor(COLOR_LINEAS)
            c.setLineWidth(0.5)
            c.rect(x, y, ancho, alto)
        dibujar(c, x, y, ancho, alto, *casilla)
    c.save()


def main():
    p = argparse.ArgumentParser(description="Genera la hoja de objetivos de las acciones finales.")
    p.add_argument("fichero", nargs="?", default="objetivos.txt",
                   help="una casilla por línea: «orden; Nombre, cargo; acción final»")
    p.add_argument("-o", "--salida", default="Objetivos.pdf")
    p.add_argument("--sin-lineas", action="store_true", help="no dibuja las líneas de corte")
    args = p.parse_args()

    casillas = leer(args.fichero)
    if not casillas:
        sys.exit(f"No hay casillas en {args.fichero}")
    generar(casillas, args.salida, not args.sin_lineas)
    print(f"{args.salida}: {len(casillas)} casillas")


if __name__ == "__main__":
    main()
