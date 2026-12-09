#!/bin/bash 

echo 
echo "· Generando PDF de Quién es quién..."
pandoc "quien_es_quien.md" -o "quien_es_quien.pdf" -V geometry:margin=1.2cm --toc -H fondo.tex
./comprimir_pdf.sh "quien_es_quien.pdf"
