# Agente del cuaderno

Convierte este cuaderno en un agente al que se le pregunta en lenguaje natural. Sigue el esquema de Paper2Agent (Miao et al., 2026, [doi:10.1038/s41586-026-11044-y](https://doi.org/10.1038/s41586-026-11044-y)): un servidor MCP con herramientas, recursos e instrucciones, y un agente que solo responde con ellos.

| Archivo | Función |
|---|---|
| `nucleo.py` | Extrae las funciones del método desde `notebooks/01_dhw_oisst_arco.py`; no las copia |
| `servidor_mcp.py` | Servidor MCP: 8 herramientas, 6 recursos y 2 instrucciones |
| `probar_agente.py` | Pruebas por el protocolo MCP contra los valores del artículo |
| `../.claude/agents/arrecifes-etp.md` | Agente de Claude Code: alcance, reglas y advertencias |
| `../.mcp.json` | Conecta el servidor al abrir el repositorio |

## Usar

Requiere [uv](https://docs.astral.sh/uv/), que instala las dependencias con versiones fijas la primera vez. Desde la raíz del repositorio:

```bash
claude --agent arrecifes-etp
```

Claude Code pide aprobar el servidor `arrecifes-etp` la primera vez. Ejemplos:

- «¿Se reproduce la Figura 3a del artículo de 2020?»
- «¿En qué años superó Gorgona los 8 °C-semanas?»
- «Aplica el método a 5,5° N, 87° O entre junio y diciembre de 2023»
- «Calcula el DHW de mi sensor: ~/datos/sensor.csv»

Otro cliente MCP puede usar el servidor con `uv run --script <ruta>/agente/servidor_mcp.py` (stdio).

## Probar

```bash
uv run --script agente/probar_agente.py local   # sin red
uv run --script agente/probar_agente.py nube1   # nube, con el respaldo NetCDF
uv run --script agente/probar_agente.py nube2   # nube, solo Icechunk
```

Ejecuta `local` cada vez que cambie el cuaderno o `data/`.

## Límites

- `dhw_en_punto` obtiene el MMM de las medias mensuales de OISST, no de los 28 años de datos diarios. En los 34 sitios la diferencia máxima fue de 0,0013 °C.
- NOAA volvió a publicar unos 1 500 NetCDF el 15 de diciembre de 2026 y el índice Icechunk los rechaza («checksum has changed»). El agente lee esos meses del archivo oficial con `leer_netcdf_noaa`, la misma función del cuaderno. En una muestra de 40 archivos los valores eran iguales a los de la caché.
- Las demás herramientas usan los datos versionados en `data/`, no los más recientes de la nube.
- `dhw_de_serie_propia` lee archivos locales: no publiques el servidor en internet sin retirar o adaptar esa herramienta.
