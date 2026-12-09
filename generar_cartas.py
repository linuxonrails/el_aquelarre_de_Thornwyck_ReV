#!/usr/bin/env python3
"""
Generador de cartas de pistas para imprimir a doble cara.

Uso:
    python generar_cartas.py cartas.yaml [-o salida.pdf]

Cada carta tiene:
  - ANVERSO: logo (opcional), título, subtítulo (opcional), imagen  (p. ej. el lugar)
             y pie (opcional)
  - REVERSO: cabecera pequeña, título, texto y pie (p. ej. la pista)
Con "sin_logo: true" la carta no lleva logo en ninguna cara, pero conserva su hueco.
Con "icono_anverso: <ruta de imagen>" el anverso lleva esa imagen en el hueco
del logo (p. ej., el candado de las cartas de restricción).
Con "inicial: true" (por defecto, false) la carta es un objeto inicial: el título
del reverso termina en «(*)».
Con "pie_espejo: true" en el reverso, el pie se dibuja invertido, como reflejado
en un espejo (lo usa el Espejo de mano de Lady Henrietta).

El PDF alterna páginas: anversos, reversos, anversos, reversos...
Los reversos se colocan en espejo para que, al imprimir a doble cara,
cada reverso caiga exactamente detrás de su anverso.

Requisitos:  pip install reportlab pyyaml pillow
"""

import argparse
import io
import os
import sys
import urllib.request

import yaml
from PIL import Image
from reportlab.pdfbase.pdfmetrics import stringWidth
import re
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, A3, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

PAPELES = {"A4": A4, "A3": A3, "CARTA": letter, "LETTER": letter}

CONFIG_POR_DEFECTO = {
    "papel": "A4",
    "tamano_carta_mm": [90, 130],
    "columnas": 2,               # cartas por fila (vacío = las que quepan)
    "filas": 2,                  # filas por página (vacío = las que quepan)
    "separacion_mm": 0,          # hueco entre cartas (0 = cortes compartidos)
    "escala_texto": 1.2,         # tamaño de la descripción (1 = normal)
    "escala_titulo_anverso": 1,  # tamaño del título del anverso (1 = normal)
    "bajada_titulo_anverso_mm": 0,  # baja el título del anverso respecto al logo
    "volteo": "largo",           # "largo" o "corto": borde por el que gira la impresora
    "ajuste_reverso_mm": [0, 0], # corrige desfases de tu impresora [x, y]
    "marcas_corte": True,
    "logo": None,
    "marca_agua": True,          # imagen del anverso, desvaída, de fondo en el reverso
    "intensidad_marca_agua": 0.08,
    "alto_imagen_anverso": 0.45,  # altura fija de la imagen del anverso (fracción del alto interior)
    "colores": {
        "borde": "#000000",
        "borde_reverso": "#ffffff",
        "fondo": "#ffffff",
        "texto": "#222222",
        "cabecera": "#3b5a8a",
    },
    "fuentes": {
        "titulo": None,  # ruta a un .ttf (p. ej. Special Elite); si no, Courier-Bold
        "texto": None,   # ruta a un .ttf; si no, Helvetica
    },
}


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def fusionar(base, extra):
    """Mezcla diccionarios anidados (extra tiene prioridad)."""
    resultado = dict(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(resultado.get(k), dict):
            resultado[k] = fusionar(resultado[k], v)
        else:
            resultado[k] = v
    return resultado


class Imagenes:
    """Carga imágenes (rutas locales o URLs) con caché."""

    def __init__(self, carpeta_base):
        self.base = carpeta_base
        self.cache = {}

    def abrir(self, ruta):
        if not ruta:
            return None
        if ruta in self.cache:
            return self.cache[ruta]
        try:
            if ruta.startswith(("http://", "https://")):
                with urllib.request.urlopen(ruta, timeout=20) as r:
                    img = Image.open(io.BytesIO(r.read()))
            else:
                if not os.path.isabs(ruta):
                    ruta_abs = os.path.join(self.base, ruta)
                else:
                    ruta_abs = ruta
                img = Image.open(ruta_abs)
            img.load()
        except Exception as e:
            print(f"  ⚠ No se pudo cargar la imagen '{ruta}': {e}", file=sys.stderr)
            img = None
        self.cache[ruta] = img
        return img

    def desvaida(self, ruta, intensidad):
        """Versión aclarada de la imagen para usar como marca de agua."""
        clave = (ruta, "desvaida", intensidad)
        if clave in self.cache:
            return self.cache[clave]
        img = self.abrir(ruta)
        if img is None:
            return None
        rgba = img.convert("RGBA")
        blanco = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        blanco.alpha_composite(rgba)
        resultado = Image.blend(Image.new("RGB", rgba.size, "white"),
                                blanco.convert("RGB"), intensidad)
        self.cache[clave] = resultado
        return resultado


def registrar_fuente(nombre, ruta, por_defecto, carpeta_base):
    if ruta:
        if not os.path.isabs(ruta):
            ruta = os.path.join(carpeta_base, ruta)
        try:
            pdfmetrics.registerFont(TTFont(nombre, ruta))
            return nombre
        except Exception as e:
            print(f"  ⚠ No se pudo cargar la fuente '{ruta}': {e}. "
                  f"Uso {por_defecto}.", file=sys.stderr)
    return por_defecto


ROJO_OSCURO = "#8b0000"


def escapar(texto, negrita_roja=False):
    texto = str(texto or "")
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # Permitir *cursiva* y **negrita** sencillas
    import re
    if negrita_roja:
        # La fuente del título del anverso no tiene negrita: **texto** va en
        # rojo oscuro y subrayado
        texto = re.sub(r"\*\*(.+?)\*\*",
                       rf'<font color="{ROJO_OSCURO}"><u>\1</u></font>', texto)
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    texto = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", texto)
    return texto.strip().replace("\n", "<br/>")


def parrafo_ajustado(c, texto, fuente, color, x, y_arriba, ancho, alto_max,
                     tam_max, tam_min=5, interlineado=1.2, centrar_vertical=False,
                     negrita_roja=False, sufijo=""):
    """Dibuja un párrafo centrado, reduciendo el tamaño hasta que quepa.
    "sufijo" es marcado de reportlab que se añade tal cual al final.
    Devuelve la altura usada."""
    if not texto:
        return 0
    tam = tam_max
    while True:
        estilo = ParagraphStyle(
            "p", fontName=fuente, fontSize=tam, leading=tam * interlineado,
            alignment=TA_CENTER, textColor=color)
        p = Paragraph(escapar(texto, negrita_roja) + sufijo, estilo)
        _, alto = p.wrap(ancho, alto_max)
        # Ninguna palabra debe partirse: si la más larga no cabe, se reduce el tamaño
        palabra_max = max((stringWidth(w, fuente, tam) for w in
                           re.sub(r"[*]", "", str(texto)).split()), default=0)
        if (alto <= alto_max and palabra_max <= ancho) or tam <= tam_min:
            desplazamiento = (alto_max - alto) / 2 if centrar_vertical else 0
            p.drawOn(c, x, y_arriba - desplazamiento - alto)
            return alto
        tam -= 0.5


PPP_IMAGENES = 300     # resolución con la que se incrustan las imágenes
CALIDAD_JPEG = 90
RELLENO = 0.035        # hueco entre el borde y el contenido (fracción del ancho interior)
SEPARACION = 0.07      # separación entre elementos de la carta (ídem)
SEPARACION_SUBTITULO = 1.6  # hueco entre el título y el subtítulo del anverso (fracción de SEPARACION)


def para_pdf(img, ancho_pt, alto_pt):
    """Reduce la imagen a PPP_IMAGENES del tamaño al que se dibuja y la pasa a
    JPEG, para que el PDF no lleve las imágenes a resolución completa y sin
    comprimir. Las que tienen transparencia solo se reducen."""
    escala = min(1.0, ancho_pt / 72 * PPP_IMAGENES / img.size[0],
                 alto_pt / 72 * PPP_IMAGENES / img.size[1])
    if escala < 1:
        img = img.resize((max(1, round(img.size[0] * escala)),
                          max(1, round(img.size[1] * escala))), Image.Resampling.LANCZOS)
    if img.mode in ("RGBA", "LA", "P"):
        return ImageReader(img)
    datos = io.BytesIO()
    img.convert("RGB").save(datos, "JPEG", quality=CALIDAD_JPEG)
    datos.seek(0)
    return ImageReader(datos)


def dibujar_imagen_encajada(c, img, x, y, ancho, alto, alinear_abajo=False):
    """Dibuja la imagen dentro de la caja manteniendo proporciones."""
    if img is None:
        return
    iw, ih = img.size
    escala = min(ancho / iw, alto / ih)
    w, h = iw * escala, ih * escala
    dx = x + (ancho - w) / 2
    dy = y if alinear_abajo else y + (alto - h) / 2
    c.drawImage(para_pdf(img, w, h), dx, dy, w, h, mask="auto")


# --------------------------------------------------------------------------
# Dibujo de cada cara
# --------------------------------------------------------------------------

class Dibujante:
    def __init__(self, cfg, imagenes, fuente_titulo, fuente_texto):
        self.cfg = cfg
        self.img = imagenes
        self.ft = fuente_titulo
        self.fx = fuente_texto
        col = cfg["colores"]
        self.c_borde = HexColor(col["borde"])
        self.c_borde_reverso = HexColor(col.get("borde_reverso", col["borde"]))
        self.c_fondo = HexColor(col["fondo"])
        self.c_texto = HexColor(col["texto"])
        self.c_cabecera = HexColor(col["cabecera"])
        self.logo = imagenes.abrir(cfg.get("logo"))

    def marco(self, c, x, y, w, h, color=None):
        borde = min(w, h) * 0.055
        radio = min(w, h) * 0.05
        c.setFillColor(color or self.c_borde)
        c.roundRect(x, y, w, h, radio, stroke=0, fill=1)
        c.setFillColor(self.c_fondo)
        c.roundRect(x + borde, y + borde, w - 2 * borde, h - 2 * borde,
                    radio * 0.6, stroke=0, fill=1)
        return x + borde, y + borde, w - 2 * borde, h - 2 * borde

    def anverso(self, c, carta, x, y, w, h):
        ix, iy, iw, ih = self.marco(c, x, y, w, h)
        a = carta.get("anverso", {})
        p, m = iw * RELLENO, iw * SEPARACION
        cursor = iy + ih - p

        if self.logo is not None:
            # "sin_logo": se deja el hueco para que no se mueva nada más
            lado = iw * 0.24
            icono = self.img.abrir(carta.get("icono_anverso")) if carta.get("icono_anverso") else None
            if icono is not None:
                dibujar_imagen_encajada(c, icono, ix + (iw - lado) / 2,
                                        cursor - lado, lado, lado)
            elif not carta.get("sin_logo"):
                dibujar_imagen_encajada(c, self.logo, ix + (iw - lado) / 2,
                                        cursor - lado, lado, lado)
            cursor -= lado + m * 0.5
        cursor -= float(self.cfg.get("bajada_titulo_anverso_mm", 0)) * mm

        # Caja fija de la imagen: misma altura y misma posición en todas las cartas,
        # anclada abajo con el mismo margen inferior que lateral (m).
        alto_caja = ih * float(self.cfg.get("alto_imagen_anverso", 0.45))
        ancho_caja = iw - 2 * p
        tope_caja = iy + p + alto_caja

        # El título (y el subtítulo opcional, en la línea siguiente) ocupan el hueco
        # que queda entre el logo y la caja de la imagen.
        hueco = max(cursor - tope_caja - m * 0.6, ih * 0.05)
        subtitulo = a.get("subtitulo")
        alto_sub = 0
        if subtitulo:
            texto_sub = "*" + str(subtitulo).strip() + "*"
            tam_sub = iw * 0.065
            alto_sub = self._medir(texto_sub, self.fx, iw - 2 * p, hueco * 0.4, tam_sub, tam_min=4)
            alto_sub += m * SEPARACION_SUBTITULO
        alto_titulo = parrafo_ajustado(
            c, a.get("titulo"), self.ft, self.c_texto, ix + p, cursor,
            iw - 2 * p, max(hueco - alto_sub, ih * 0.05),
            tam_max=iw * 0.13 * float(self.cfg.get("escala_titulo_anverso", 1)),
            negrita_roja=True)
        if subtitulo:
            parrafo_ajustado(
                c, texto_sub, self.fx, self.c_cabecera, ix + p,
                cursor - alto_titulo - m * SEPARACION_SUBTITULO, iw - 2 * p, hueco * 0.4,
                tam_max=tam_sub, tam_min=4)

        # Pie opcional: ocupa la parte baja de la caja de la imagen, que se
        # encoge sin moverse de arriba (el título no cambia de sitio).
        alto_pie = self.pie(c, a.get("pie"), ix, iy, iw, ih)
        alto_caja -= alto_pie

        img = self.img.abrir(a.get("imagen"))
        if img is not None:
            iw_img, ih_img = img.size
            # Se escala a la altura de la caja; si queda más ancha, se recorta por los lados.
            ancho_escalado = alto_caja * iw_img / ih_img
            if ancho_escalado > ancho_caja:
                ancho_px = int(round(ih_img * ancho_caja / alto_caja))
                x0 = (iw_img - ancho_px) // 2
                img = img.crop((x0, 0, x0 + ancho_px, ih_img))
                ancho_escalado = ancho_caja
            dx = ix + p + (ancho_caja - ancho_escalado) / 2
            c.drawImage(para_pdf(img, ancho_escalado, alto_caja), dx, iy + p + alto_pie,
                        ancho_escalado, alto_caja, mask="auto")

    def reverso(self, c, carta, x, y, w, h):
        ix, iy, iw, ih = self.marco(c, x, y, w, h, self.c_borde_reverso)
        a = carta.get("anverso", {})
        r = carta.get("reverso", {})
        p, m = iw * RELLENO, iw * SEPARACION

        # Marca de agua: la imagen del anverso, muy suave, al fondo
        if self.cfg.get("marca_agua") and a.get("imagen"):
            fondo = self.img.desvaida(a["imagen"],
                                      self.cfg.get("intensidad_marca_agua", 0.08))
            dibujar_imagen_encajada(c, fondo, ix + p, iy + p,
                                    iw - 2 * p, ih * 0.72, alinear_abajo=True)

        cursor = iy + ih - p * 0.8

        # Logo pequeño arriba a la derecha
        lado_logo = iw * 0.15
        if self.logo is not None and not carta.get("sin_logo"):
            dibujar_imagen_encajada(c, self.logo, ix + iw - p * 0.6 - lado_logo,
                                    cursor - lado_logo, lado_logo, lado_logo)

        # Cabecera (p. ej. el lugar) con subrayado
        cabecera = r.get("cabecera")
        if cabecera:
            ancho_cab = iw - 2 * (lado_logo + p * 0.6)
            alto_cab = parrafo_ajustado(
                c, cabecera, self.fx, self.c_cabecera,
                ix + (iw - ancho_cab) / 2, cursor - lado_logo * 0.15,
                ancho_cab, lado_logo, tam_max=iw * 0.05, tam_min=4)
            y_linea = cursor - lado_logo * 0.15 - alto_cab - 1.5
            c.setStrokeColor(self.c_cabecera)
            c.setLineWidth(0.5)
            c.line(ix + iw * 0.2, y_linea, ix + iw * 0.8, y_linea)
        cursor -= lado_logo + m * 0.5

        # Pie (se reserva su espacio abajo)
        alto_pie = self.pie(c, r.get("pie"), ix, iy, iw, ih,
                            espejo=r.get("pie_espejo", False))

        # Título
        alto_titulo = parrafo_ajustado(
            c, r.get("titulo"), self.ft, self.c_texto, ix + p, cursor,
            iw - 2 * p, ih * 0.3, tam_max=iw * 0.11,
            sufijo="&nbsp;(*)" if carta.get("inicial") else "")
        cursor -= alto_titulo + m * 1.0

        # Subtítulo opcional (tipo de carta: Reliquia, Hechizo, Objeto de gran valor...)
        subtitulo = r.get("subtitulo")
        if subtitulo:
            cursor += m * 0.55
            alto_sub = parrafo_ajustado(
                c, "*" + str(subtitulo).strip() + "*", self.fx, self.c_cabecera,
                ix + p, cursor, iw - 2 * p, ih * 0.1, tam_max=iw * 0.055, tam_min=4)
            cursor -= alto_sub + m * 0.9

        # Texto principal en el espacio restante
        alto_disp = cursor - (iy + p + alto_pie)
        if alto_disp > 0:
            parrafo_ajustado(c, r.get("texto"), self.fx, self.c_texto,
                             ix + p, cursor, iw - 2 * p, alto_disp,
                             tam_max=iw * 0.062 * float(self.cfg.get("escala_texto", 1)), tam_min=4, interlineado=1.4,
                             centrar_vertical=True)

    def pie(self, c, pie, ix, iy, iw, ih, espejo=False):
        """Dibuja el pie abajo, con una raya encima, y devuelve el alto que ocupa.
        Con espejo=True, el texto sale invertido en horizontal."""
        if not pie:
            return 0
        p, m = iw * RELLENO, iw * SEPARACION
        estilo_alto = ih * 0.16
        # Tamaño justo para que "*Devuelve esta carta a su lugar" quepa en una línea
        ref = "*Devuelve esta carta a su lugar"
        tam_pie = min(iw * 0.085,
                      (iw - 2 * p) * 0.97 / stringWidth(ref, self.fx, 1))
        alto_pie = self._medir(pie, self.fx, iw - 2 * p, estilo_alto, tam_pie)
        c.saveState()
        if espejo:
            # Refleja respecto al eje vertical del centro de la carta
            c.translate(2 * ix + iw, 0)
            c.scale(-1, 1)
        parrafo_ajustado(c, pie, self.fx, self.c_texto, ix + p,
                         iy + p + alto_pie, iw - 2 * p, estilo_alto,
                         tam_max=tam_pie)
        c.restoreState()
        y_sep = iy + p + alto_pie + m * 0.4
        c.setStrokeColor(self.c_texto)
        c.setLineWidth(0.4)
        c.line(ix + iw * 0.25, y_sep, ix + iw * 0.75, y_sep)
        return alto_pie + m * 0.8

    def _medir(self, texto, fuente, ancho, alto_max, tam_max, tam_min=5):
        tam = tam_max
        while True:
            estilo = ParagraphStyle("m", fontName=fuente, fontSize=tam,
                                    leading=tam * 1.2, alignment=TA_CENTER)
            _, alto = Paragraph(escapar(texto), estilo).wrap(ancho, alto_max)
            if alto <= alto_max or tam <= tam_min:
                return alto
            tam -= 0.5


# --------------------------------------------------------------------------
# Maquetación en páginas
# --------------------------------------------------------------------------

def marcas_de_corte(c, xs, ys, largo=4 * mm, separacion=1.5 * mm):
    """Marcas en los márgenes alineadas con los bordes de las cartas."""
    c.setStrokeColor(HexColor("#000000"))
    c.setLineWidth(0.3)
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    for x in xs:
        c.line(x, y_max + separacion, x, y_max + separacion + largo)
        c.line(x, y_min - separacion, x, y_min - separacion - largo)
    for y in ys:
        c.line(x_min - separacion, y, x_min - separacion - largo, y)
        c.line(x_max + separacion, y, x_max + separacion + largo, y)


def generar(ruta_yaml, ruta_pdf):
    with open(ruta_yaml, encoding="utf-8") as f:
        datos = yaml.safe_load(f) or {}

    base = os.path.dirname(os.path.abspath(ruta_yaml))
    cfg = fusionar(CONFIG_POR_DEFECTO, datos.get("config"))
    lugares = datos.get("lugares") or {}

    # Expandir cartas: lugar -> anverso/cabecera, copias
    cartas = []
    for i, carta in enumerate(datos.get("cartas") or [], 1):
        carta = dict(carta)
        nombre_lugar = carta.get("lugar")
        if nombre_lugar:
            if nombre_lugar not in lugares:
                sys.exit(f"Error: la carta {i} usa el lugar '{nombre_lugar}', "
                         f"que no está definido en 'lugares'.")
            lugar = lugares[nombre_lugar] or {}
            # El anverso hereda del lugar el título, la imagen y el subtítulo;
            # la carta puede sobrescribir cualquiera de ellos (p. ej. solo el subtítulo).
            anverso = {
                "titulo": lugar.get("titulo", nombre_lugar),
                "imagen": lugar.get("imagen"),
                "subtitulo": lugar.get("subtitulo"),
            }
            anverso.update(carta.get("anverso") or {})
            carta["anverso"] = anverso
            carta["reverso"] = dict(carta.get("reverso") or {})
            # "cabecera" opcional en el lugar: texto distinto para el reverso
            carta["reverso"].setdefault(
                "cabecera", lugar.get("cabecera", lugar.get("titulo", nombre_lugar)))
        for _ in range(int(carta.get("copias", 1))):
            cartas.append(carta)

    if not cartas:
        sys.exit("Error: no hay cartas en el fichero.")

    papel = PAPELES.get(str(cfg["papel"]).upper(), A4)
    pw, ph = papel
    cw, ch = (v * mm for v in cfg["tamano_carta_mm"])
    sep = cfg["separacion_mm"] * mm
    margen_min = 8 * mm
    def caben(ancho, alto):
        return (int((ancho - 2 * margen_min + sep) // (cw + sep)),
                int((alto - 2 * margen_min + sep) // (ch + sep)))

    cols, filas = caben(pw, ph)
    # Si caben más girando el papel, lo giramos
    cols_h, filas_h = caben(ph, pw)
    pedidas_c, pedidas_f = cfg.get("columnas"), cfg.get("filas")
    if pedidas_c or pedidas_f:
        pedidas_c, pedidas_f = int(pedidas_c or cols), int(pedidas_f or filas)
        if cols >= pedidas_c and filas >= pedidas_f:
            cols, filas = pedidas_c, pedidas_f
        elif cols_h >= pedidas_c and filas_h >= pedidas_f:
            pw, ph = ph, pw
            cols, filas = pedidas_c, pedidas_f
        else:
            sys.exit(f"Error: {pedidas_c}x{pedidas_f} cartas de "
                     f"{cfg['tamano_carta_mm'][0]}x{cfg['tamano_carta_mm'][1]} mm "
                     f"no caben en {cfg['papel']}. Reduce el tamaño de carta.")
    elif cols_h * filas_h > cols * filas:
        pw, ph = ph, pw
        cols, filas = cols_h, filas_h

    if cols < 1 or filas < 1:
        sys.exit("Error: las cartas no caben en el papel elegido.")

    por_pagina = cols * filas
    ancho_total = cols * cw + (cols - 1) * sep
    alto_total = filas * ch + (filas - 1) * sep
    x0 = (pw - ancho_total) / 2
    y0 = (ph - alto_total) / 2
    ajx, ajy = (v * mm for v in cfg["ajuste_reverso_mm"])
    volteo = str(cfg["volteo"]).lower()

    fuente_titulo = registrar_fuente("FuenteTitulo", cfg["fuentes"].get("titulo"),
                                     "Courier-Bold", base)
    fuente_texto = registrar_fuente("FuenteTexto", cfg["fuentes"].get("texto"),
                                    "Helvetica", base)
    dib = Dibujante(cfg, Imagenes(base), fuente_titulo, fuente_texto)

    rl_config.useA85 = 0  # imágenes en binario, sin el 25 % extra del ASCII85
    c = canvas.Canvas(ruta_pdf, pagesize=(pw, ph))
    c.setTitle(datos.get("titulo", "Cartas"))

    def posicion(indice, es_reverso):
        col, fila = indice % cols, indice // cols
        if es_reverso:
            if volteo == "corto":
                fila = filas - 1 - fila
            else:
                col = cols - 1 - col
        x = x0 + col * (cw + sep)
        y = y0 + alto_total - (fila + 1) * ch - fila * sep
        if es_reverso:
            x, y = x + ajx, y + ajy
        return x, y

    xs = sorted({x0 + i * (cw + sep) for i in range(cols)} |
                {x0 + i * (cw + sep) + cw for i in range(cols)})
    ys = sorted({y0 + j * (ch + sep) for j in range(filas)} |
                {y0 + j * (ch + sep) + ch for j in range(filas)})

    num_hojas = (len(cartas) + por_pagina - 1) // por_pagina
    for h in range(num_hojas):
        lote = cartas[h * por_pagina:(h + 1) * por_pagina]
        for es_reverso in (False, True):
            for i, carta in enumerate(lote):
                x, y = posicion(i, es_reverso)
                if es_reverso:
                    dib.reverso(c, carta, x, y, cw, ch)
                else:
                    dib.anverso(c, carta, x, y, cw, ch)
            if cfg.get("marcas_corte") and not es_reverso:
                marcas_de_corte(c, xs, ys)
            c.showPage()

    c.save()
    print(f"✔ {len(cartas)} cartas en {num_hojas} hoja(s) "
          f"({num_hojas * 2} páginas, {cols}x{filas} por cara) → {ruta_pdf}")


def main():
    ap = argparse.ArgumentParser(description="Genera cartas a doble cara en PDF.")
    ap.add_argument("entrada", help="Fichero YAML con las cartas")
    ap.add_argument("-o", "--salida", help="PDF de salida (por defecto, mismo nombre)")
    args = ap.parse_args()
    salida = args.salida or os.path.splitext(args.entrada)[0] + ".pdf"
    generar(args.entrada, salida)


if __name__ == "__main__":
    main()
