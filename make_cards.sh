#!/bin/bash 

echo 
echo "· Generando PDF de las cartas..."
python3 generar_cartas.py cartas.yaml
# ./comprimir_pdf.sh "cartas.pdf"
