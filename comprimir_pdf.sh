#!/bin/bash
# Comprime un PDF con Ghostscript (/printer: imágenes a 300 ppp, calidad de imprenta).
# Uso: ./comprimir_pdf.sh fichero.pdf
# Si el resultado no es más pequeño, conserva el original.

pdf="$1"
tmp="${pdf%.pdf}.tmp.pdf"

gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.5 -dPDFSETTINGS=/printer \
   -dNOPAUSE -dQUIET -dBATCH -sOutputFile="$tmp" "$pdf" || { rm -f "$tmp"; exit 1; }

antes=$(stat -c %s "$pdf")
despues=$(stat -c %s "$tmp")
if [ "$despues" -lt "$antes" ]; then
  mv "$tmp" "$pdf"
  echo "  $pdf comprimido: $((antes/1024)) KB → $((despues/1024)) KB"
else
  rm -f "$tmp"
  echo "  $pdf no se reduce; se deja como estaba"
fi
