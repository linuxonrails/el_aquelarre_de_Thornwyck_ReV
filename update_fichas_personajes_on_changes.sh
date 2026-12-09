#!/bin/bash 

while inotifywait -e modify fichas_personajes.md; do
  ./make_fichas_personajes.sh
done