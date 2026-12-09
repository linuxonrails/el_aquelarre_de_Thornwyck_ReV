#!/bin/bash 

echo 
echo "· Generando PDF de la resolución..."
pandoc "Resolucion.md" -o "Resolucion.pdf" -V geometry:margin=1.5cm --toc -H cebra.tex
