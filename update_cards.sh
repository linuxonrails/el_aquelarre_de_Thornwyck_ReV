#!/bin/bash

ls cartas.yaml | entr python3 generar_cartas.py cartas.yaml -o cartas.pdf
