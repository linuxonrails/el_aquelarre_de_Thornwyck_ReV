#!/usr/bin/env python3
"""
Genera los retratos individuales de las fichas (imagenes/pjs/<personaje>.png) a
partir de las imágenes de grupo (imagenes/pjs/grupo_*.jpg): el personaje se queda
en color y el resto de la imagen (los demás personajes y el fondo) pasa a gris,
aclarado, para que solo resalte él.

Uso:
    python generar_retratos.py [--depurar CARPETA]

Cómo funciona:
- Las figuras se separan del fondo claro por su luminosidad (o su saturación).
- Las columnas vacías entre figuras dividen la imagen en tantas franjas como
  personajes tiene el grupo, de izquierda a derecha (ver GRUPOS).
- En la franja de cada personaje, su silueta (rellena por dentro) se queda en
  color; todo lo demás se aclara con la misma fórmula que los retratos antiguos:
  gris = 255 - ACLARADO * (255 - luminosidad).

Requisitos:  pip install opencv-python numpy scipy
"""

import argparse
import os

import cv2
import numpy as np
from scipy import ndimage as ndi

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagenes", "pjs")

# Personajes de cada imagen de grupo, de izquierda a derecha.
GRUPOS = {
    "grupo_a.jpg": ["mabel", "alice", "edmund", "alfie"],
    "grupo_b.jpg": ["hester", "freddie", "kitty", "ingrid", "sam"],
    "grupo_d.jpg": ["toby", "silas", "molly", "arthur", "agnes"],
}
# grupo_e.jpg (Hawke, Madame Isolde y el profesor) no se usa aquí: es un montaje
# hecho a partir de richard.jpg, iris.png y grimthorpe.jpg (y de la antigua
# grupo_e.jpg, de la que salieron los recortes del profesor y Hawke).

UMBRAL_LUZ = 32        # cuánto más oscuro que el fondo tiene que ser un píxel de figura
UMBRAL_SATURACION = 60 # o cuánto color tiene que tener
ACLARADO = 0.33        # 0 = blanco, 1 = gris sin aclarar
SUELO = 0.10           # parte inferior que no cuenta para buscar los huecos entre figuras
BORDE_SUAVE = 1.5      # desenfoque del borde de la silueta (px)
DENSIDAD_VENTANA = 15  # ventana (px) para medir la densidad de tinta
DENSIDAD_MINIMA = 0.7  # por debajo, son puntos sueltos del suelo o del fondo
CIERRE = 12            # radio (px) para cerrar los contornos de la silueta
CIERRE_GRANDE = 40     # radio (px) para encontrar las prendas claras dentro de la figura
BORDE_CLARO = 25       # ancho (px) del borde exterior claro que se añade a la figura
TEXTURA_MINIMA = 6     # desviación de luminosidad por debajo de la cual una zona es fondo liso
UMBRAL_OSCURO = 130    # en la franja del suelo solo cuenta lo muy oscuro (zapatos, botas)


def mascara_figuras(img):
    """Píxeles que pertenecen a alguna figura (sin rellenar)."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    luz = lab[..., 0].astype(float)
    sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1].astype(float)
    fondo = np.median(np.concatenate([luz[:40].ravel(), luz[:, :40].ravel(), luz[:, -40:].ravel()]))
    tinta = (luz < fondo - UMBRAL_LUZ) | (sat > UMBRAL_SATURACION)
    # El suelo y las manchas del fondo son puntos sueltos: solo cuenta la tinta densa
    densidad = ndi.uniform_filter(tinta.astype(float), DENSIDAD_VENTANA)
    tinta &= densidad > DENSIDAD_MINIMA
    tinta = ndi.binary_closing(tinta, structure=np.ones((5, 5)), iterations=2)
    oscuro = ndi.binary_closing(luz < fondo - UMBRAL_OSCURO, structure=np.ones((5, 5)), iterations=2)
    # Píxeles que parecen fondo: claros y casi sin color
    vacio = (luz > fondo - UMBRAL_LUZ / 2) & (sat < UMBRAL_SATURACION / 2)
    # ... o lisos (las manchas del fondo de acuarela; las prendas tienen textura)
    media = ndi.uniform_filter(luz, 9)
    textura = np.sqrt(np.maximum(ndi.uniform_filter(luz * luz, 9) - media * media, 0))
    vacio |= (textura < TEXTURA_MINIMA) & (luz > fondo - 2 * UMBRAL_LUZ)
    return tinta, oscuro, vacio


def inicio_suelo(tinta, xs):
    """Fila donde empieza la franja del suelo, medida en los huecos entre figuras
    (que están vacíos por encima del suelo). Si no hay suelo, el alto de la imagen."""
    alto = tinta.shape[0]
    filas = []
    for c in xs[1:-1]:
        ventana = tinta[:, max(0, c - 10):c + 10].mean(axis=1)
        llenas = np.where(ventana[alto // 2:] > 0.3)[0]
        if len(llenas):
            filas.append(alto // 2 + llenas[0])
    return int(np.median(filas)) - 5 if filas else alto


def cortes(tinta, n):
    """Columnas que separan n figuras: los n-1 mínimos más profundos de la
    ocupación por columnas (en el centro del tramo, si hay varias columnas vacías)."""
    alto, ancho = tinta.shape
    ocupacion = tinta[: int(alto * (1 - SUELO))].sum(axis=0).astype(float)
    suave = ndi.uniform_filter1d(ocupacion, 15)
    ocupadas = np.where(suave > suave.max() * 0.05)[0]
    izq, der = ocupadas[0], ocupadas[-1]   # extremos del grupo de figuras
    separacion = (der - izq) // (2 * n)    # distancia mínima entre dos cortes
    candidatos = []
    for x in np.argsort(suave, kind="stable"):
        if x < izq + separacion or x > der - separacion:
            continue
        if all(abs(x - c) >= separacion for c in candidatos):
            candidatos.append(int(x))
        if len(candidatos) == n - 1:
            break
    xs = []
    for c in sorted(candidatos):
        # Centrar el corte en el tramo de columnas igual de vacías
        nivel = suave[c] + 1
        a = c
        while a > 0 and suave[a - 1] <= nivel:
            a -= 1
        b = c
        while b < ancho - 1 and suave[b + 1] <= nivel:
            b += 1
        xs.append((a + b) // 2)
    return [0] + xs + [ancho]


def silueta(tinta, oscuro, vacio, suelo, x0, x1):
    """Silueta rellena de la figura de la franja [x0, x1). En la franja del suelo
    solo cuentan los píxeles muy oscuros, para no colorear el suelo."""
    franja = np.zeros_like(tinta)
    franja[:, x0:x1] = tinta[:, x0:x1]
    franja[suelo:] &= oscuro[suelo:]
    etiquetas, n = ndi.label(franja)
    if n == 0:
        return franja
    # Fuera las manchas del fondo que tocan los bordes de la imagen (arriba, izquierda o derecha)
    bordes = set(np.unique(etiquetas[0])) | set(np.unique(etiquetas[:, 0])) | set(np.unique(etiquetas[:, -1]))
    areas = ndi.sum(franja, etiquetas, range(1, n + 1))
    grandes = [i + 1 for i in np.where(areas >= max(1500, areas.max() * 0.02))[0] if i + 1 not in bordes]
    if not grandes:
        return np.zeros_like(tinta)
    # La figura es la mancha mayor; las demás solo cuentan si están a su altura y entre sus extremos
    mayor = max(grandes, key=lambda i: areas[i - 1])
    cajas = ndi.find_objects(etiquetas)
    cx = cajas[mayor - 1][1]
    grandes = [i for i in grandes if cajas[i - 1][1].start >= cx.start - 20 and cajas[i - 1][1].stop <= cx.stop + 20]
    m = np.isin(etiquetas, grandes)
    # Cerrar los contornos abiertos (prendas claras de borde difuso) antes de rellenar
    disco = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * CIERRE + 1, 2 * CIERRE + 1))
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, disco).astype(bool)
    # Zonas claras con algo de color (un chal de lana, una camisa) dentro del contorno
    # de la figura: no son tinta, pero tampoco fondo. Se añaden las que quedan dentro de
    # la silueta cerrada con un radio grande y no son fondo conectado con el exterior.
    fondo_abierto, _ = ndi.label(vacio)
    exterior = np.isin(fondo_abierto, np.unique(np.concatenate([
        fondo_abierto[0], fondo_abierto[:, 0], fondo_abierto[:, -1]])))
    exterior &= fondo_abierto > 0
    grande = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * CIERRE_GRANDE + 1, 2 * CIERRE_GRANDE + 1))
    envolvente = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, grande).astype(bool)
    envolvente[suelo:] = False
    envolvente[:, :x0] = False
    envolvente[:, x1:] = False
    m |= envolvente & ~exterior
    # Y las que forman el borde exterior de la figura (un hombro claro), si están pegadas a ella
    borde = ndi.binary_dilation(m, iterations=BORDE_CLARO) & ~m & ~exterior
    borde[suelo:] = False
    borde[:, :x0] = False
    borde[:, x1:] = False
    m |= borde
    # Rellenar por dentro, salvo los huecos de fondo que llegan al suelo (entre las piernas)
    huecos, nh = ndi.label(ndi.binary_fill_holes(m) & ~m)
    if nh:
        fondo = ndi.mean(vacio, huecos, range(1, nh + 1))
        cajas = ndi.find_objects(huecos)
        rellenar = [i + 1 for i in range(nh) if fondo[i] < 0.8 or cajas[i][0].stop < suelo - 40]
        m |= np.isin(huecos, rellenar)
    return m


def retrato(img, mascara):
    luz = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(float)
    gris = 255 - ACLARADO * (255 - luz)
    gris = np.repeat(gris[..., None], 3, axis=2)
    alfa = cv2.GaussianBlur(mascara.astype(float), (0, 0), BORDE_SUAVE)[..., None]
    return np.clip(alfa * img + (1 - alfa) * gris, 0, 255).astype(np.uint8)


def main():
    p = argparse.ArgumentParser(description="Genera los retratos individuales a partir de las imágenes de grupo.")
    p.add_argument("--depurar", metavar="CARPETA", help="guarda también las máscaras para revisarlas")
    args = p.parse_args()

    for grupo, personajes in GRUPOS.items():
        img = cv2.imread(os.path.join(CARPETA, grupo))
        if img is None:
            raise SystemExit(f"No encuentro {grupo}")
        tinta, oscuro, vacio = mascara_figuras(img)
        xs = cortes(tinta, len(personajes))
        suelo = inicio_suelo(tinta, xs)
        for nombre, x0, x1 in zip(personajes, xs, xs[1:]):
            m = silueta(tinta, oscuro, vacio, suelo, x0, x1)
            cv2.imwrite(os.path.join(CARPETA, f"{nombre}.png"), retrato(img, m))
            if args.depurar:
                os.makedirs(args.depurar, exist_ok=True)
                cv2.imwrite(os.path.join(args.depurar, f"{nombre}_mascara.png"), m.astype(np.uint8) * 255)
            print(f"{grupo} → {nombre}.png")


if __name__ == "__main__":
    main()
