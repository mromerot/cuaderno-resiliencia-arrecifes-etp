"""Carga las funciones científicas DESDE el cuaderno, sin copiarlas.

`notebooks/01_dhw_oisst_arco.py` sigue siendo la única fuente del método. Aquí se extraen
por nombre las funciones y constantes que usa el agente y se ejecutan solo esas definiciones
(no las celdas que descargan datos o dibujan). Si el cuaderno cambia, el agente cambia con él;
si alguna definición desaparece o se duplica, la carga falla con un mensaje claro.
"""
import ast
import re
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CUADERNO = RAIZ / "notebooks" / "01_dhw_oisst_arco.py"
DATOS = RAIZ / "data"
SALIDAS = Path(__file__).resolve().parent / "salidas"

NOMBRES = {"URL_ICECHUNK", "URL_NETCDF", "CLIM_INI", "CLIM_FIN", "UMBRAL_HOTSPOT", "VENTANA_DIAS", "FIG3A", "EVENTOS",
           "abrir_oisst_diario", "archivo_reemplazado", "leer_netcdf_noaa", "calcular_dhw", "dhw_con_mmm", "resumen_cmp", "res_ct", "figura_3a"}


def _nombres_definidos(nodo):
    if isinstance(nodo, ast.FunctionDef):
        return {nodo.name}
    if isinstance(nodo, ast.Assign):
        planos = [e for t in nodo.targets for e in (t.elts if isinstance(t, ast.Tuple) else [t])]
        return {e.id for e in planos if isinstance(e, ast.Name)}
    return set()


def cargar_cuaderno(ruta=CUADERNO, nombres=NOMBRES):
    # jupytext comenta las órdenes %pip y deja vacío el bloque `if`
    fuente = re.sub(r"(?m)^(\s+)# %pip.*$", r"\1pass", ruta.read_text(encoding="utf-8"))
    nodos, vistos = [], []
    for nodo in ast.parse(fuente).body:
        definidos = _nombres_definidos(nodo) & nombres
        if definidos:
            nodos.append(nodo)
            vistos += definidos
    if sorted(vistos) != sorted(nombres):
        raise RuntimeError(f"El cuaderno ya no define exactamente una vez: "
                           f"{sorted(n for n in nombres if vistos.count(n) != 1)}")
    import icechunk
    import xarray as xr
    espacio = {"np": np, "pd": pd, "xr": xr, "icechunk": icechunk, "plt": plt, "time": time}
    exec(compile(ast.Module(nodos, []), str(ruta), "exec"), espacio)
    return espacio


nb = cargar_cuaderno()
SITIOS_FIG3A = list(nb["FIG3A"])


@lru_cache
def sitios():
    return pd.read_csv(DATOS / "sitios_coordenadas.csv")


@lru_cache
def maxdhw():
    return pd.read_csv(DATOS / "maxDHW_1982_2026.csv")


@lru_cache
def sst_cache():
    return pd.read_csv(DATOS / "sst_diaria_sitios.csv.gz", index_col=0, parse_dates=True)


@lru_cache
def coraltemp():
    return pd.read_csv(DATOS / "coraltemp_dhw_diario_sitios.csv.gz", parse_dates=["fecha"])


def resolver_sitio(nombre):
    """Nombre exacto del sitio, sin distinguir mayúsculas; error con sugerencias si no existe."""
    limpio = re.sub(r"[\s-]+", "_", nombre.strip()).lower()
    todos = {s.lower(): s for s in sitios().Site}
    if limpio in todos:
        return todos[limpio]
    parecidos = [s for m, s in todos.items() if limpio.split("_")[0] in m]
    raise ValueError(f"Sitio desconocido: {nombre!r}. Parecidos: {parecidos or 'ninguno'}. "
                     "Usa listar_sitios para ver los 34 nombres.")


def _leer(datos, intentos=6):
    """Lee de la nube con los mismos hilos y reintentos que el cuaderno."""
    for k in range(intentos):
        try:
            return datos.compute(scheduler="threads", num_workers=8)
        except Exception as e:
            if k == intentos - 1 or nb["archivo_reemplazado"](e):   # un archivo reemplazado no se arregla reintentando
                raise
            time.sleep(2 * (k + 1))


@lru_cache
def _cubo(grupo):
    return nb["abrir_oisst_diario"](grupo)


def mmm_mensual(lat, lon360):
    """MMM de un píxel a partir de las medias mensuales. Devuelve (mmm, lat y lon del píxel)."""
    s = (_cubo("monthly").sst_mean.squeeze("zlev")
         .sel(time=slice(f"{nb['CLIM_INI']}-01-01", f"{nb['CLIM_FIN']}-12-31"))
         .sel(lat=lat, lon=lon360, method="nearest"))
    v = _leer(s)
    if bool(v.isnull().any()):
        raise ValueError(f"El píxel más cercano ({float(v.lat):.3f}, {float(v.lon):.3f}) no tiene SST completa "
                         "en 1985–2012 (probablemente es tierra). Elige un punto mar adentro.")
    return float(v.groupby("time.month").mean().max()), float(v.lat), float(v.lon)


def sst_diaria_nube(lat, lon360, ini, fin):
    """SST diaria de un píxel por bloques mensuales. Devuelve (sst, preliminar, días leídos del NetCDF).

    El repositorio Icechunk apunta a los NetCDF de NOAA y rechaza los que NOAA volvió a publicar
    después de indexarlos (pasó con ~1 500 archivos el 2026-12-15). Esos meses, y los que fallen tras
    varios reintentos, se leen directamente del archivo oficial."""
    cubo = _cubo("daily")
    partes, prel, directos = [], [], 0
    for mes in pd.period_range(ini, fin, freq="M"):
        a, z = max(ini, mes.start_time), min(fin, mes.end_time.normalize())
        corte = slice(a, z + pd.Timedelta(hours=23, minutes=59))   # los datos están a las 12:00 UTC
        p = _leer(cubo.preliminary.sel(time=corte))
        dias = pd.DatetimeIndex(p.time.values).normalize()
        try:
            v = _leer(cubo.sst.isel(zlev=0).sel(time=corte).sel(lat=lat, lon=lon360, method="nearest")).values
        except Exception:   # archivo reemplazado por NOAA, o el repositorio no responde
            with ThreadPoolExecutor(8) as ex:
                v = np.array(list(ex.map(lambda d: float(nb["leer_netcdf_noaa"](d).sel(lat=lat, lon=lon360, method="nearest")), dias)))
            directos += len(dias)
        partes.append(pd.Series(v.astype(float), index=dias))
        prel.append(pd.Series(p.values.astype(bool), index=dias))
    return pd.concat(partes), pd.concat(prel), directos


def ultimo_dia_nube():
    return pd.Timestamp(_cubo("daily").time.values[-1]).normalize()


def dibujar_figura_3a(anio_fin):
    """Ejecuta figura_3a del cuaderno con los datos versionados; devuelve la ruta del PNG."""
    m = maxdhw()
    nb.update(maxdhw=m, ultimo=int(m.Year.max()), sst=sst_cache())
    SALIDAS.mkdir(exist_ok=True)
    ruta = SALIDAS / f"fig3a_1982_{anio_fin}"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plt.close(nb["figura_3a"](anio_fin, ruta))
    return ruta.with_suffix(".png")
