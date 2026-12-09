# El Aquelarre de Thornwyck

Partida de misterio en vivo para 10 a 17 jugadores (Kent, 21 de septiembre de 1940).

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
