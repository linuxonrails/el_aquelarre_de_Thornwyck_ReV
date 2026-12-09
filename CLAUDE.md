# El Aquelarre de Thornwyck — partida de misterio en vivo

Partida de rol en vivo ambientada en el castillo de Thornwyck (Kent), la noche del 21 de septiembre de 1940. Asesinato de Lady Henrietta, aquelarre de brujas, nazis del Sol Negro y una secta que adora al Que Duerme. Todo el contenido está en **español de España**.

## Archivos

| Archivo | Qué es |
| --- | --- |
| `El Aquelarre de Thornwyck — Partida de misterio.md` | Guía de preparación y referencia (no la leen los jugadores): tramas, cronología, reparto, preparación y atrezo, lugares, todas las cartas en tablas. |
| `fichas_personajes.md` | Una ficha por personaje (información pública y secreta). Se imprime con pandoc. |
| `Resolucion.md` | Desenlace en dos partes: *Votación y acciones* (se lee mientras se actúa; **sin nombres ni soluciones**) y *Desvelamiento* (consecuencias, finales, epílogos y repaso de objetivos; se lee al acabar). Lo leen los jugadores al terminar la partida. Se imprime con `make_resolucion.sh`. |
| `para_todos_los_jugadores.md` | Lo que reciben todos los jugadores: el *Texto para leer en voz alta* y, tras un `\newpage`, el *Desarrollo de la partida*, las *Reglas especiales* y la tabla *Lugares* (versión sin spoilers de las del documento: si cambia una, cambia la otra). Se imprime con `make_para_todos_los_jugadores.sh`. |
| `quien_es_quien.md` | *Quién es quién*, que reciben todos los jugadores: copia literal de la *Información pública* de las 17 fichas, con las imágenes de grupo (si cambia una ficha, cambia aquí). Se imprime con `make_quien_es_quien.sh`. |
| `chronicle_thornwyck.html` | Periódico *The London Evening Chronicle* del 19 de septiembre de 1940, que tienen disponible todos los jugadores. Se convierte a `chronicle_thornwyck_19_septiembre_1940.pdf` con Chrome (la orden está en un comentario del HTML). **Cerrado: ya está impreso a color en A3; no se modifica más.** |
| `cartas.yaml` | Textos de todas las cartas. **Fuente de verdad de los textos de las cartas.** |
| `generar_cartas.py` | Genera el PDF de cartas a doble cara a partir de `cartas.yaml`. |
| `imagenes/` | Imágenes de los anversos y el logo. |

Generar las cartas:

```bash
python generar_cartas.py cartas.yaml -o cartas.pdf
```

Requiere `pip install reportlab pyyaml pillow`. Debe generar todas las cartas sin errores; el aviso de una imagen que falta no es un error del script.

Tras cada cambio, regenera los PDF afectados. El usuario reimprimirá todo el material completo: **no** generes ni guardes `*_cambios.pdf` (`make_cambios.sh` queda como herramienta opcional, solo si lo pide).

## Normas de trabajo

1. **Sincronía obligatoria.** Cualquier cambio en el texto o el título de una carta se hace en `cartas.yaml` **y** en la fila correspondiente del documento. Si afecta a un personaje (posesiones, lo que sabe, objetivos), se actualiza también su ficha. El YAML manda: si el documento y el YAML no coinciden, se copia lo del YAML al documento.
2. **Antes de cambiar la historia, avisa.** Si un cambio obliga a tocar la trama, la cronología o varias fichas, primero describe los cambios previstos y espera confirmación.
3. **Detecta incoherencias.** Tras cada cambio, comprueba si choca con la cronología, las edades, otras cartas o las fichas, y avisa.
4. **Recuentos.** Si se añade, quita o mueve una carta, actualiza la tabla *Lugares* del documento (número de cartas por lugar) y el párrafo «Son N cartas de pista…».
5. **Byline.** La tercera línea del documento (`Oct 10, 2026, 18:15 · @David`, tras el título y una línea en blanco) se actualiza con la fecha y hora (Europe/Madrid) de cada cambio.
6. **Responde en español** y de forma breve.

## Formato (pandoc)

- **No borrar** ninguna línea `\newpage`.
- **Respetar el ancho de los separadores** de las tablas tal como están (p. ej. `| ----- | ------------------------------------------------------------ |`); no los normalices.
- Deja **una línea en blanco** antes de cada lista y de cada tabla, o pandoc no las reconoce.
- **Comillas tipográficas** “ ” en los textos de cartas. Algunas cartas usan comillas latinas « » a propósito (testamento, nota de Henrietta para Mabel); no las cambies.
- Nombres de personajes en **negrita** dentro del texto de las visiones.
- Las horas de las fichas van en tablas `| Hora | Qué ocurrió |`, con los lugares y personajes en negrita. Las horas solo van en la tabla; la prosa del secreto cuenta el porqué, sin repetir horas.
- Solo juegan adultos: ningún menor de edad jugará a este juego. Las fichas de los niños (Freddie, Kitty, Sam y Toby) no necesitan un lenguaje infantil.

## cartas.yaml

- `lugares:` define título, subtítulo opcional, cabecera del reverso e imagen de cada mazo. Los lugares que piden una llave, un objeto o una condición para entrar llevan `·RESTRINGIDO·` en el título y una `cabecera` sin él; los que solo se abren en la Fase 2 (Viejo Blackmoor, Alrededores del castillo) no lo llevan.
- Cada carta: `- lugar: <id>  # CÓDIGO` y un bloque `reverso:` con `titulo`, `subtitulo` (opcional: *Conjuro*, *Reliquia*, *Anhelo escrito*, *Objeto de gran valor*…), `texto` y `pie` (opcional, p. ej. «Devuelve esta carta a su lugar»).
- `inicial: true` (a nivel de carta, junto a `lugar`; por defecto, false) marca las cartas iniciales: el título del reverso termina en «(*)». Lo llevan las 16 de la tabla *Cartas iniciales*.
- `reverso: pie_espejo: true` dibuja el pie invertido, como en un espejo (solo D6, el Espejo de mano).
- Una carta puede llevar `anverso: subtitulo:` y conservar el título y la imagen del lugar (lo usan las Visiones: nombre del personaje, con número romano si se repite: «Lady Henrietta (I)», «(II)»).
- El comentario `# CÓDIGO` (B3, HE1, VI10…) es el mismo código que la columna `#` del documento. Mantenlos alineados.
- Las cartas de habilidad (habilidades de un solo uso: PQ, CC, RG, TQ, LZ1–LZ5; y las permanentes de Hawke, MO, y de Alice, Mabel y Kitty, LA1–LA3, «Leer el aura», y de Alice, RS, «El Resplandor», que no salen de la partida) van tras las tapas, sin `lugar`: anverso «Habilidad de X» con el retrato recortado de `imagenes/pjs/cartas/`, cabecera HABILIDAD y el pie «Esta carta no se puede robar ni intercambiar» en las dos caras (TQ, Telequinesis: «…ni intercambiar y solo surte efecto en el desenlace»). Tienen su tabla *Cartas de habilidad* en el documento y se citan en la ficha de su dueño.
- Las tapas de mazo (restricciones) están al principio y no aparecen en el documento. Llevan el pie «Esta carta no se roba» en las dos caras (`anverso: pie:` y `reverso: pie:`) y `icono_anverso: imagenes/logo_candado.jpg` (el candado, en el hueco del logo del anverso).

## Documento

- Cada lugar tiene su sección `### Lugar` con una tabla `| # | Título | Texto | Dev. | Trama |`. El texto de la carta va en una sola línea (los saltos de línea del YAML se convierten en espacios).
- Visiones: tabla `| # | Lugar | Protagonista | Visión |`.
- Cartas iniciales y objetos encantados tienen sus propias tablas.
- La columna *Trama* usa una sola etiqueta de esta lista: Asesinato, Impostor, Nazis, Secta, Heredero, Aquelarre, Estrella, Reliquias, Maremoto, Guardiana, Profundos, Molly, Alice, Traidor, Dagget, Puente, Pista falsa. Reutilízalas.

## Fichas

- Estructura de cada personaje: `## Nombre, cargo` → pronunciación → `#### Información pública` → `\newpage` → `#### Información secreta` (**En resumen** de una a tres frases, Quién eres, A quién conoces, Tu secreto, ¿Qué recuerdas de esta noche?, Objetivos, Habilidades, **Objetos relacionados**, **Acción final (Nº)**, **Atrezo sugerido**).
- **Objetos relacionados** cuenta en un párrafo breve, desde el punto de vista del personaje, qué cartas de los mazos son suyas o hablan de él y por qué, con su título reconocible (sin el objeto inicial, que ya va en **Objeto inicial**). No es una lista ni invita a buscarlas; si una carta cambia de título o de sentido, actualízalo aquí.
- El orden de las acciones finales (1º Hawke … 16º Edmund, 17º Madame Isolde) debe coincidir con la tabla de acciones finales de `Resolucion.md`.

## Datos clave para no romper la coherencia

- La asesina es **Ingrid** (*Nixe*), del Sol Negro: Maldición del ahogado a las 20:30 desde su habitación; a las 21:35–21:45 apuñala el cadáver, esconde cuchillo y frasco (con el mechón y el corazón) en la sala de armaduras, el Canto bajo la cama de Henrietta y la llave dorada en la torre sur. Cierra su habitación con llave y esconde la Llave de bronce rúnica en un tarro de pimienta de la cocina (K7).
- El falso profesor Grimthorpe es **Kessler** (*Möwe*); **Silas Marsh** es *Rotkehlchen* y líder de los Hijos de la Marea.
- Pelo: Ingrid lo tiene largo y moreno, siempre recogido bajo la toca (nadie se lo ha visto). La Sra. Dagget, largo y gris. Henrietta lo tenía gris y corto (el mechón del frasco, A4; los jugadores lo saben por el *Texto para leer en voz alta* de `para_todos_los_jugadores.md`). Kessler, canoso (sin indicar el largo, para que el jugador pueda llevar peluca): se lo tiñe de gris (tinte del botiquín, BA1). Otras cartas que usan el pelo: el cepillo de Henrietta vacío (D2) y el «chico rubio» de la libreta de Molly (SV3, Freddie). No hay cabellos en el cadáver, y ni Molly (21:50, «una mujer» en el pasillo) ni la visión VI1 describen el pelo. Morenos: Mabel, Alfie, Hawke, Molly, Silas, Toby, Hobbs (con algunas canas) e Ingrid (bajo la toca). Castaño oscuro: Edmund. Rubios: los Hollis, Hester y Alice; rubio oscuro: Iris (va en la información pública de cada ficha, «- Pelo: …»). Todos los Ashworth son morenos (Molly es una Ashworth de sangre).
- La Estrella de Abramelin está en un escondite mágico de una pared del pasillo, visible solo en el espejo de mano de Henrietta. Henrietta la llevaba oculta encima y la escondió a las 20:05 (Sam la vio).
- Hobbs (52) es hijo de Henrietta. Su padre, Will, un mozo, la violó; Agnes Dagget (70) lo mató en el parto de 1888 (VI10) y lo escondió en el osario de la torre sur (TS4). Dagget crió a Hobbs. El espíritu de Will, despertado por los sacrificios de Molly, posee a Sam desde que este se asomó al osario la noche del 20; no sabe quién lo mató, culpa a Henrietta y quiere que el Que Duerme sea invocado y que se sepa quién lo mató.
- Runa de pasión: en la cena (19:00), al brindar, Ingrid traza una runa de pasión sobre el mantel y susurra los nombres de Alice y del profesor; Alice se enamora de Kessler sin saber que es magia. Ingrid solo quería enamorar a Alice de Kessler, no al revés, y lo hizo sin avisarle (actúa a menudo sin avisar a su jefe): Kessler no lo sabe ni ha notado las atenciones de Alice (no va en su ficha). Ingrid no sabe que Alice es del MI5: le parecía demasiado atenta y no le quitaba ojo al profesor, y enamorada lo defenderá en vez de sospechar. Solo lo vio Hester, que reconoce la runa; Toby ve que Alice no le quita ojo al profesor. No hay botella ni filtro. Mientras no tenga el Amuleto del corazón cerrado (CU2), Alice no puede acusar al profesor ni hacerle daño (votarlo, elegirlo en su acción final ni usar contra él nada que le perjudique); Kessler no tiene esa limitación.
- Molly (16) no es una Pike: Dagget la cambió en la cuna (VI12). Es, de sangre, hija de los Ashworth, de Manchester.
- **Iris Ashworth** (16; dice tener 19), *Madame Isolde*, adivina de Londres (opcional): la verdadera Pike y nieta de Dagget, cambiada en la cuna; no lo sabe, y Dagget no la reconoce. Tiene sangre de bruja y la posee a ratos el espíritu de Lady Morwenna (sabe que es una bruja muerta, no su nombre). Su nombre real es secreto: en público y en la *Resolución* es Madame Isolde. Llegó a Blackmoor Cross el 18 (Taberna del Ancla) y al castillo a las 20:20 (le abre Hobbs; Henrietta la manda esperar en la sala de estar porque antes tiene que hablar a solas con Arthur). Poseída de 21:10 a 21:59, vuelve en sí en el pasillo, junto a la pared del escondite. Nadie sabe por qué la invitó Henrietta (en la guía: un sueño con Morwenna). Acción final 17º: seguir a alguien.
