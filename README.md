# Calor acumulado (DHW) en arrecifes del Pacífico Tropical Oriental, 1982–2026

Cuaderno reproducible que actualiza hasta 2026 la **Figura 3a** de [Romero-Torres et al. (2020)](https://doi.org/10.1111/gcb.15126) —el DHW máximo anual de los cinco arrecifes mejor representados— con la temperatura superficial del mar (SST) de **NOAA OISST v2.1 leída desde la nube en formato ARCO** (Icechunk/Zarr), **sin descargar archivos**.

Está construido sobre la plantilla CRC000 de los Cuadernos Reproducibles de Conocimiento del Riesgo (UNGRD).

> **Estado: borrador publicado, sin *release* ni DOI.** Sitio: <https://mromerot.github.io/cuaderno-resiliencia-arrecifes-etp/>. Las secciones de CoralTemp y de la película aún no se han probado en un Colab real. Falta la revisión humana de cifras y referencias.

## Qué hace

1. Abre el repositorio Icechunk de OISST v2.1 (`data.source.coop`, acceso anónimo) y extrae la serie diaria de 34 sitios (1981-09-01 → 2026-11-16).
2. Calcula el DHW con el método del artículo (climatología 1985–2012, HotSpot ≥ 1 °C, ventana de 84 días) y el máximo anual.
3. **Valida** contra el `maxDHW.csv` publicado (1982–2014): 1 121 sitios-año, r = 1,000, error absoluto medio 0,003 °C-semanas.
4. Dibuja la Figura 3a hasta 2026 (2026 queda marcado como parcial; los últimos 14 días son preliminares).
5. **Contrasta** con el DHW de CoralTemp (NOAA Coral Reef Watch, 5 km, vía ERDDAP de PacIOOS) en los cinco sitios: coincide hasta 2014 (sesgo −0,04 °C-semanas) pero desde 2015 OISST queda por debajo (sesgo −3,1; error absoluto medio 3,6). Las cifras con OISST son, por tanto, conservadoras. El diagnóstico muestra que el método es idéntico (con la SST y el MMM de CoralTemp se reproduce su DHW, r = 1,00) y que el MMM de CoralTemp es 0,2–0,5 °C menor; esto explica la brecha solo en parte.
6. Genera una **película MP4** semanal de la anomalía de SST del Pacífico Tropical Oriental (2015–16 y 2023–2026) desde el mismo repositorio en la nube.

## Estructura

| Ruta | Contenido |
|---|---|
| `notebooks/01_dhw_oisst_arco.py` | Fuente del cuaderno (formato *percent* de jupytext). Es el archivo que se edita |
| `notebooks/01_dhw_oisst_arco.ipynb` | Cuaderno ejecutado (se genera con `jupytext --to ipynb`) |
| `article.md` | Artículo en MyST: incrusta las figuras del cuaderno por etiqueta (`fig-3a`, `fig-validacion`) |
| `data/sitios_coordenadas.csv`, `data/maxDHW_paper2020.csv` | Entradas tomadas del repositorio del artículo (etiqueta V1.4) |
| `data/sst_diaria_sitios.csv.gz` | Caché de la SST diaria por sitio (el cuaderno solo pide a la nube los días nuevos) |
| `data/coraltemp_dhw_diario_sitios.csv.gz` | Caché del DHW diario de CoralTemp en los cinco sitios (el cuaderno solo pide los días nuevos) |
| `data/coraltemp_sst_hotspot_sitios.csv.gz` | Caché de la SST, el HotSpot y la anomalía diarios de CoralTemp (2008–2026, cinco sitios) |
| `data/maxDHW_1982_2026.csv` | Resultado: DHW y SST máximos anuales por sitio (`parcial` marca el último año) |
| `images/` | Figuras generadas (`fig3a_dhw_1982_2026.png/.svg`, `validacion_dhw.png`, `comparacion_coraltemp.png`, `pto_anomalia_fotograma.png`) y la película `pto_anomalia_sst_semanal.mp4` (8 MB) |
| `environment.yml` | Entorno con versiones exactas (Python 3.12) |
| `agente/`, `.mcp.json`, `.claude/agents/arrecifes-etp.md` | Agente conversacional del cuaderno (servidor MCP); ver [`agente/README.md`](agente/README.md) |
| `_templates/`, `fonts/`, `scripts/`, `myst.yml` | Plantilla Typst del PDF y utilidades de maquetación (heredadas de CRC000) |

## Reproducir

**En Google Colab** (sin descargar nada): abre `notebooks/01_dhw_oisst_arco.ipynb`; la primera celda instala las dependencias y el cuaderno lee los sitios y la SST directamente de la nube (~12 min sin caché).

**En local:**

```bash
conda env create -f environment.yml && conda activate cuaderno-dhw-etp
cd notebooks && jupyter lab 01_dhw_oisst_arco.ipynb
# sitio y PDF (requiere Node >= 22 y mystmd >= 1.13)
myst build --html
sh scripts/compilar_pdf.sh
```

Para editar el cuaderno: modifica el `.py`, regenera con `jupytext --to ipynb notebooks/01_dhw_oisst_arco.py` y ejecútalo.

## Fuentes y citación

- **SST:** Huang, B. et al. (2020). *NOAA 0.25-degree Daily OISST, Version 2.1*. NOAA NCEI. [doi:10.25921/RE9P-PT57](https://doi.org/10.25921/RE9P-PT57); Huang et al. (2021), *J. Climate* 34(8). [doi:10.1175/JCLI-D-20-0166.1](https://doi.org/10.1175/JCLI-D-20-0166.1). Acceso por el repositorio Icechunk de la comunidad *ocean-icechunks*, que referencia los NetCDF oficiales de NOAA.
- **Método y sitios:** Romero-Torres et al. (2020) y su repositorio [anampc/ETP_reef_resilience](https://github.com/anampc/ETP_reef_resilience/tree/V1.4).

## Limitaciones conocidas

- Solo se actualiza el estrés térmico: no hay cobertura coralina posterior a 2014.
- Píxel de 0,25° (~28 km); umbrales de 4 y 8 °C-semanas heredados de sistemas estacionales.
- Frente a CoralTemp, el DHW con OISST es menor desde 2015 (−3,1 °C-semanas de sesgo medio en 2015–2026); la causa se explica solo en parte (MMM de CoralTemp 0,2–0,5 °C menor; SST diaria casi igual) y no se pudo separar el efecto de cada factor. El contraste cubre solo los cinco sitios de la Figura 3a y usa el servidor de PacIOOS, no el de NOAA.
- El texto del artículo de 2020 dice «Santa Cruz, DHW = 27,71 en 1982»; los datos dan 27,72 en **1983** (1982: 0,32).

## Pendientes antes de publicar

- Decidir si se asigna un número de la serie `crcNNN` y se hace un *release* (crea un registro permanente en Zenodo).
- Ejecutar en un Colab real y probar Binder.
- Verificación humana de cifras y referencias (hay un apartado de uso de IA en el artículo).
- Decidir el correo de la persona autora de correspondencia (`myst.yml` lo exige para `corresponding`).
- Regenerar `metadata/escaneo_seguridad.md` (hoy describe la plantilla) y revisar `SECURITY.md`.
- Revisión experta y separar el efecto del MMM y de la SST diaria en la brecha con CoralTemp.
- Ejecutar en Colab limpio las secciones nuevas (CoralTemp y película; esta necesita `ffmpeg`, que Colab trae).

## Licencias

Código: Apache-2.0 (`LICENSE`). Contenido: CC-BY-4.0 (declarado en `myst.yml`; falta añadir el archivo de licencia, como en los cuadernos 001–003). Los datos de SST son de NOAA (acceso abierto; NOAA pide atribución y no implicar respaldo).
