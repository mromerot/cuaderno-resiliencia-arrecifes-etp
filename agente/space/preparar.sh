#!/bin/sh
# Reúne en una carpeta lo que el Space necesita. Uso: sh agente/space/preparar.sh <carpeta nueva>
set -e
cd "$(dirname "$0")/../.."
d="$1"; [ -n "$d" ] && [ ! -e "$d" ] || { echo "Da una carpeta que no exista"; exit 1; }
mkdir -p "$d/agente" "$d/notebooks" "$d/data"
cp agente/space/app.py agente/space/README.md agente/space/requirements.txt "$d/"
cp agente/nucleo.py agente/servidor_mcp.py "$d/agente/"
cp notebooks/01_dhw_oisst_arco.py "$d/notebooks/"
cp data/*.csv data/sst_diaria_sitios.csv.gz data/coraltemp_dhw_diario_sitios.csv.gz "$d/data/"
cp article.md references.bib LICENSE "$d/"
