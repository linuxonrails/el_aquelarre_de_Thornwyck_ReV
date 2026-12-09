# El Aquelarre de Thornwyck

![Portada](Portada.jpg)

Partida de misterio en vivo (rol en vivo con cartas) para **10 a 17 jugadores adultos**, en español. Dura unas **tres horas y media**.

Castillo de Thornwyck, en la costa de Kent, noche del 21 de septiembre de 1940. Mientras Londres arde bajo el Blitz, Lady Henrietta Thornwyck aparece muerta en su biblioteca. El puente arde, el teléfono no funciona y a medianoche llega la bajamar más extrema en doscientos años. Entre los invitados y el servicio hay brujas, espías nazis, un agente del MI5 y una secta que adora a algo que duerme bajo el mar. Cada jugador tiene sus secretos y sus objetivos; las pistas se roban de los mazos de cartas de cada lugar del castillo.

Es gratuita y libre: puedes descargarla, imprimirla, jugarla, adaptarla y compartirla (ver [Licencia](#licencia)).

## Descarga

Todo el material listo para imprimir está en este repositorio, en PDF. Descárgalo entero con **Code → Download ZIP** o abre cada PDF y pulsa el botón de descarga.

| PDF | Para quién | Cómo imprimirlo |
| --- | --- | --- |
| [`El Aquelarre de Thornwyck — Partida de misterio.pdf`](El%20Aquelarre%20de%20Thornwyck%20%E2%80%94%20Partida%20de%20misterio.pdf) | Solo quien organiza (y no juega, o no le importa saberlo todo): tramas, cronología, reparto, preparación y todas las cartas. | Opcional. |
| [`fichas_personajes.pdf`](fichas_personajes.pdf) | Una ficha por jugador: información pública y secreta. | A4. Entrega a cada jugador solo la suya. |
| [`cartas.pdf`](cartas.pdf) | Mazos de pistas de cada lugar, cartas iniciales, de habilidad y Visiones. | A4 a **doble cara**; luego se recortan (4 cartas por cara). |
| [`para_todos_los_jugadores.pdf`](para_todos_los_jugadores.pdf) | Todos: texto inicial, desarrollo de la partida, reglas y lugares. | Una o varias copias. |
| [`quien_es_quien.pdf`](quien_es_quien.pdf) | Todos: información pública de los 17 personajes. | Una o varias copias. |
| [`chronicle_thornwyck_19_septiembre_1940.pdf`](chronicle_thornwyck_19_septiembre_1940.pdf) | Todos: el periódico del 19 de septiembre de 1940. | A3 a color, si puede ser. |
| [`Resolucion.pdf`](Resolucion.pdf) | Todos, **al final**: votación, acciones finales y desenlace. | Una copia; no la abráis antes de tiempo. |
| [`pegatinas.pdf`](pegatinas.pdf) | Pegatinas o tarjetas con el nombre de cada personaje. | A4, 6 por hoja. |
| [`Objetivos.pdf`](Objetivos.pdf) | Papelitos para escribir en secreto el objetivo de la acción final. | A4, 4 por hoja; se recortan. |

## Cómo se juega

1. **Antes de la partida.** Reparte los personajes (si sois menos de 17, las *Reglas especiales* de `para_todos_los_jugadores.pdf` dicen cuáles son opcionales) y entrega a cada jugador su ficha unos días antes, para que la lea y prepare su disfraz. Recorta las cartas y sepáralas en un montón por lugar.
2. **El día de la partida.** Sigue el *Desarrollo de la partida* de `para_todos_los_jugadores.pdf`: preparación de la mesa, lectura en voz alta del texto inicial, presentación de los personajes, dos fases de investigación de una hora (cada jugador gasta tokens para robar cartas de los lugares) con sus fases de deducción, votación y acciones finales.
3. **El desenlace.** Al acabar, un jugador lee en voz alta la `Resolucion.pdf`, paso a paso.

Material extra: 5 o 6 tokens de investigación por jugador y fase (fichas de póquer, botones, monedas…), un lápiz para cada jugador y, si queréis, el atrezo que sugiere cada ficha.

## Licencia

*El Aquelarre de Thornwyck* © 2026 David Moreno. El contenido (textos, imágenes y PDF) se publica con licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es); el código, con [GPL-3.0](https://www.gnu.org/licenses/gpl-3.0.html); la fuente Special Elite, con [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Detalles en [`LICENSE.md`](LICENSE.md).

Las ilustraciones se han generado con [Artflow](https://app.artflow.ai/). Los personajes y la historia son ficción; cualquier parecido con personas reales es coincidencia.

---

# Para editar la partida

Si quieres modificar la partida, los PDF se generan a partir de los archivos fuente con [pandoc](https://pandoc.org/) (y LaTeX) y Python 3 (`pip install reportlab pyyaml pillow`).

## Archivos

| Archivo | Qué es | Se genera con |
| --- | --- | --- |
| `El Aquelarre de Thornwyck — Partida de misterio.md` | Guía de preparación y referencia (no la leen los jugadores) | `make_main_doc.sh` |
| `fichas_personajes.md` | Fichas de los 17 personajes | `make_fichas_personajes.sh` |
| `para_todos_los_jugadores.md` | Texto inicial, reglas y lugares, para todos | `make_para_todos_los_jugadores.sh` |
| `quien_es_quien.md` | Información pública de los 17 personajes, para todos | `make_quien_es_quien.sh` |
| `Resolucion.md` | Votación, acciones finales, finales y epílogos | `make_resolucion.sh` |
| `cartas.yaml` | Textos de todas las cartas (`generar_cartas.py`) | `make_cards.sh` |
| `chronicle_thornwyck.html` | Periódico del 19 de septiembre de 1940 | Chrome (orden en el comentario del HTML) |

`make_all.sh` hace una copia en `backup/` y regenera todos los PDF.

`make_cambios.sh` compara con lo ya impreso (etiqueta git `impreso`) y genera `cartas_cambios.pdf` (solo las cartas nuevas o cambiadas, a doble cara) y `<documento>_cambios.pdf` (solo las páginas cambiadas); borra los que ya no tienen cambios. Es opcional: `make_all.sh` no lo llama y los `*_cambios.pdf` no se guardan en el repositorio. Tras reimprimir: `git tag -f -a impreso -m "…"`.

Las cartas se generan con `python3 generar_cartas.py cartas.yaml -o cartas.pdf` (requiere `pip install reportlab pyyaml pillow`); `update_cards.sh` las regenera cada vez que cambia `cartas.yaml` (usa `entr`). Opciones del YAML por carta: `sin_logo: true` (sin logo en ninguna cara), `icono_anverso: <imagen>` (imagen en el hueco del logo del anverso, p. ej. el candado) y `pie_espejo: true` en el reverso (pie invertido, como en un espejo).

## Aplicar marco a una imagen

```sh
mogrify -shave 5x5 -bordercolor black -border 5 fichero.jpg
```
