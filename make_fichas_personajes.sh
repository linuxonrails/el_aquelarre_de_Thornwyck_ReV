#!/bin/bash 

echo 
echo "· Generando PDF de las fichas (manual)..."
pandoc "fichas_personajes.md" -o "fichas_personajes.pdf" -V geometry:margin=1.5cm --toc -H cebra.tex
./comprimir_pdf.sh "fichas_personajes.pdf"
