#!/bin/bash 

while inotifywait -e modify quien_es_quien.md; do
  ./make_quien_es_quien.sh
done