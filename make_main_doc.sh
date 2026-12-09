#!/bin/bash 

echo 
echo "· Generando PDF de la partida de misterio..."
pandoc "El Aquelarre de Thornwyck — Partida de misterio.md" -o "El Aquelarre de Thornwyck — Partida de misterio.pdf" -V geometry:margin=1.5cm --toc -H cebra.tex
