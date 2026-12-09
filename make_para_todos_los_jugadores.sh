#!/bin/bash 

echo 
echo "· Generando PDF para todos los jugadores..."
pandoc "para_todos_los_jugadores.md" -o "para_todos_los_jugadores.pdf" -V geometry:margin=1.3cm --toc -H cebra.tex
