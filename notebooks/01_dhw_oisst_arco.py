# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# ---
# title: Calor acumulado (DHW) en arrecifes del Pacífico Tropical Oriental, 1982–2026
# subtitle: Actualización de la Figura 3a de Romero-Torres et al. (2020) con OISST v2.1 en la nube (ARCO)
# description: Recalcula los grados-semana de calentamiento (DHW) de cinco arrecifes del Pacífico Tropical Oriental leyendo OISST v2.1 directamente desde un repositorio Icechunk en la nube, sin descargar archivos.
# authors:
#   - name: Mauricio Romero-Torres
#     orcid: 0000-0003-3282-0372
# ---

# %% [markdown]
# ## Contexto y objetivo
#
# En el Pacífico Tropical Oriental (PTO) los arrecifes coralinos sufren estrés térmico sobre todo durante los eventos El Niño. Romero-Torres et al. (2020) midieron ese estrés con los **grados-semana de calentamiento** (DHW, por *degree heating weeks*) hasta 2014 y encontraron que, pese a caídas temporales, la cobertura coralina del PTO no declinó en 44 años. Desde entonces ocurrieron dos El Niño intensos (2015–16 y 2023–24).
#
# **Objetivo.** Actualizar hasta 2026 la Figura 3a del artículo (el DHW máximo anual de los arrecifes mejor representados) con una metodología *Analysis-Ready, Cloud-Optimized* (ARCO): la temperatura superficial del mar (SST) se lee desde la nube, en formato Zarr/Icechunk, **sin descargar archivos**. Antes de extender la serie se comprueba que el cálculo reproduce los valores publicados de 1982–2014.

# %% [markdown]
# ## Datos y métodos
#
# **SST.** NOAA OISST v2.1 (AVHRR), diaria, rejilla de 0,25° {cite:p}`huang2021`. Se lee de un repositorio [Icechunk](https://icechunk.io) público en Source Cooperative cuyas referencias apuntan a los NetCDF oficiales de NOAA en AWS; el acceso es anónimo.
#
# **DHW.** Se sigue el método del artículo original, equivalente al de NOAA Coral Reef Watch {cite:p}`liu2006`:
#
# 1. Climatología mensual 1985–2012 de la SST en cada sitio y *máxima media mensual* (MMM) como el mayor de los 12 promedios.
# 2. *HotSpot* diario = SST − MMM; se conservan solo los valores ≥ 1 °C.
# 3. DHW = suma de los HotSpots de los últimos 84 días (12 semanas) dividida entre 7.
# 4. DHW máximo de cada año por sitio.
#
# Sitios y coordenadas: los 34 puntos del repositorio del artículo (`Coordinates.csv`, versión V1.4). Cada sitio toma el píxel de OISST que lo contiene.

# %%
# Instalación mínima solo en Google Colab (en local usa environment.yml)
import sys
if "google.colab" in sys.modules:
    # %pip install -q "icechunk>=2.2.2,<3" "zarr>=3.1" "xarray>=2025.7" dask pandas matplotlib imageio-ffmpeg h5netcdf h5py certifi

# %%
import os, time, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import icechunk
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

warnings.filterwarnings("ignore", category=UserWarning)
print("Python", sys.version.split()[0], "| icechunk", icechunk.__version__, "| xarray", xr.__version__)

# Carpetas: dentro del repositorio se usa ../data y ../images; en Colab, carpetas locales.
RAIZ = Path("..") if Path("../data").exists() else Path(".")
DATOS = RAIZ / "data"; DATOS.mkdir(exist_ok=True)
IMAGENES = RAIZ / "images"; IMAGENES.mkdir(exist_ok=True)

URL_ICECHUNK = "https://data.source.coop/ocean-icechunks/noaa-oisst/oisst.icechunk"
URL_NETCDF = "https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr"   # respaldo
BASE_REPO_ARTICULO = "https://raw.githubusercontent.com/anampc/ETP_reef_resilience/V1.4"
CLIM_INI, CLIM_FIN = 1985, 2012          # climatología del artículo
UMBRAL_HOTSPOT, VENTANA_DIAS = 1.0, 84   # °C y 12 semanas

# %% [markdown]
# ### Lectura de los datos de entrada
#
# Las coordenadas de los sitios y los valores publicados del artículo (para validar) son archivos pequeños; si no están en `data/` se leen del repositorio del artículo.

# %%
def leer_csv_local_o_url(nombre_local, ruta_url, **kw):
    local = DATOS / nombre_local
    return pd.read_csv(local if local.exists() else f"{BASE_REPO_ARTICULO}/{ruta_url}", **kw)

sitios = leer_csv_local_o_url("sitios_coordenadas.csv", "DHW/Data/Coordinates.csv")
paper = leer_csv_local_o_url("maxDHW_paper2020.csv", "Data/maxDHW.csv", na_values="NA")
print(len(sitios), "sitios;", sitios.lon.min(), "<= lon <=", sitios.lon.max(), "(grados este, 0–360)")
sitios.head(3)

# %% [markdown]
# ### Apertura del repositorio en la nube (ARCO)
#
# `xr.open_zarr` solo lee los metadatos; los datos se traen por *chunks* (un día global por *chunk*) cuando se piden.
#
# El repositorio no contiene la SST diaria: apunta a los NetCDF oficiales de NOAA y comprueba que no hayan cambiado desde que se indexaron. Si NOAA vuelve a publicar un archivo (ocurrió con unos 1 500 en diciembre de 2026), Icechunk lo rechaza con el error *checksum has changed*. En ese caso, o si el repositorio deja de responder, `leer_netcdf_noaa` lee ese día del archivo oficial, en memoria y sin guardarlo.

# %%
def abrir_oisst_diario(grupo="daily"):
    repo = icechunk.Repository.open(icechunk.http_storage(URL_ICECHUNK))
    credenciales = icechunk.containers_credentials(
        {p: icechunk.s3_anonymous_credentials() for p in repo.config.virtual_chunk_containers}
    )
    store = repo.reopen(authorize_virtual_chunk_access=credenciales).readonly_session("main").store
    return xr.open_zarr(store, group=grupo, consolidated=False, chunks={})

def archivo_reemplazado(error):
    """¿Icechunk rechazó el dato porque NOAA volvió a publicar el NetCDF después de indexarlo?"""
    return "checksum" in str(error)

def leer_netcdf_noaa(fecha, intentos=6):
    """Mapa global de SST (°C) de un día, leído del NetCDF oficial de NOAA (~1,6 MB) sin guardarlo."""
    import io, ssl, urllib.request, certifi
    url = f"{URL_NETCDF}/{fecha:%Y%m}/oisst-avhrr-v02r01.{fecha:%Y%m%d}.nc"
    for k in range(intentos):
        try:
            with urllib.request.urlopen(url, timeout=30, context=ssl.create_default_context(cafile=certifi.where())) as r:
                contenido = r.read()
            break
        except Exception:                           # error transitorio de red
            if k == intentos - 1: raise
            time.sleep(2 * (k + 1))
    with xr.open_dataset(io.BytesIO(contenido), engine="h5netcdf") as d:
        return d.sst.squeeze(drop=True).load()

oisst = abrir_oisst_diario()
print("Cobertura diaria:", str(oisst.time.values[0])[:10], "→", str(oisst.time.values[-1])[:10],
      "| variables:", list(oisst.data_vars))
print("Tamaño lógico del cubo (no descargado):", round(oisst.sst.nbytes / 1e9), "GB")

# %% [markdown]
# ### Extracción de series de SST por sitio
#
# Se pide al repositorio solo el píxel de cada sitio, por bloques anuales. El resultado se guarda en `data/sst_diaria_sitios.csv.gz` (unos pocos MB) como caché: en ejecuciones posteriores solo se piden los días nuevos y se vuelven a pedir los marcados como *preliminares* (NOAA los reemplaza por la versión final después de unas dos semanas).

# %%
from concurrent.futures import ThreadPoolExecutor

ARCHIVO_CACHE = DATOS / "sst_diaria_sitios.csv.gz"
lat_s = xr.DataArray(sitios.lat.values, dims="sitio")
lon_s = xr.DataArray(sitios.lon.values, dims="sitio")

def extraer_bloque(ini, fin, intentos=6):
    """SST diaria (°C) de los sitios entre dos fechas, píxel más cercano.
    Reintenta si la conexión con el almacenamiento en la nube se cae; si no vuelve, lee los NetCDF oficiales."""
    fin = fin + pd.Timedelta(hours=23, minutes=59)   # los datos están a las 12:00 UTC de cada día
    b = oisst.sst.isel(zlev=0).sel(time=slice(ini, fin))
    b = b.sel(lat=lat_s, lon=lon_s, method="nearest")
    for k in range(intentos):
        try:
            valores = b.compute(scheduler="threads", num_workers=8).values
            break
        except Exception as e:                      # error transitorio de red
            if archivo_reemplazado(e) or k == intentos - 1:   # reintentar no sirve: se busca el mes afectado
                meses = pd.period_range(ini, fin, freq="M")
                if len(meses) > 1:
                    return pd.concat([extraer_bloque(max(ini, m.start_time), min(fin, m.end_time).normalize(), intentos=3)
                                      for m in meses])
                motivo = "NOAA reemplazó archivos" if archivo_reemplazado(e) else "el repositorio en la nube no responde"
                print(f"  {meses[0]}: {motivo}; se lee el NetCDF oficial", flush=True)
                with ThreadPoolExecutor(8) as ex:
                    valores = np.stack(list(ex.map(
                        lambda f: leer_netcdf_noaa(f).sel(lat=lat_s, lon=lon_s, method="nearest").values,
                        pd.DatetimeIndex(b.time.values))))
                break
            print(f"  reintento {k+1} ({type(e).__name__})", flush=True); time.sleep(5 * (k + 1))
    df = pd.DataFrame(valores, index=pd.DatetimeIndex(b.time.values).normalize(),
                      columns=sitios.Site.values)
    df.insert(0, "preliminar", oisst.preliminary.sel(time=slice(ini, fin)).values)
    return df

def construir_serie_sst():
    previo = None
    if ARCHIVO_CACHE.exists():
        previo = pd.read_csv(ARCHIVO_CACHE, index_col=0, parse_dates=True)
        previo = previo[~previo.preliminar]            # lo preliminar se vuelve a pedir
        inicio = previo.index.max() + pd.Timedelta(days=1)
    else:
        inicio = pd.Timestamp(str(oisst.time.values[0])[:10])
    fin = pd.Timestamp(str(oisst.time.values[-1])[:10])
    bloques = []
    for anio in range(inicio.year, fin.year + 1):
        a = max(inicio, pd.Timestamp(anio, 1, 1)); z = min(fin, pd.Timestamp(anio, 12, 31))
        if a > z: continue
        t0 = time.time(); bloques.append(extraer_bloque(a, z))
        print(f"{anio}: {len(bloques[-1])} días en {time.time()-t0:.0f} s", flush=True)
        # guarda avance parcial para poder reanudar si el proceso se interrumpe
        pd.concat([x for x in (previo, *bloques) if x is not None]).round(2).to_csv(ARCHIVO_CACHE)
    nuevo = pd.concat(bloques) if bloques else None
    todo = pd.concat([x for x in (previo, nuevo) if x is not None])
    todo = todo[~todo.index.duplicated(keep="last")].sort_index()
    todo.round(2).to_csv(ARCHIVO_CACHE)
    return todo

sst = construir_serie_sst()
dias_esperados = pd.date_range(sst.index.min(), sst.index.max())
assert len(dias_esperados.difference(sst.index)) == 0, "faltan días en la serie"
print(sst.index.min().date(), "→", sst.index.max().date(), "|", len(sst), "días |",
      int(sst.preliminar.sum()), "preliminares")

# %% [markdown]
# ## Cálculo del DHW
#
# La función implementa el método descrito arriba. Se comprueba primero con casos sintéticos cuyo resultado se conoce a mano.

# %%
def calcular_dhw(serie, clim=(CLIM_INI, CLIM_FIN)):
    """DHW diario (°C-semanas) de una serie diaria de SST. Devuelve (dhw, mmm)."""
    c = serie[(serie.index.year >= clim[0]) & (serie.index.year <= clim[1])]
    mmm = c.groupby(c.index.month).mean().max()
    hotspot = (serie - mmm).clip(lower=0)
    estres = hotspot.where(hotspot.isna() | (hotspot >= UMBRAL_HOTSPOT), 0.0)   # NaN se propaga, como en R
    dhw = (estres / 7).rolling(VENTANA_DIAS, min_periods=VENTANA_DIAS).sum()
    return dhw, mmm

# Los eventos de prueba se ubican en 2013, fuera de la climatología (1985–2012), para que el MMM sea exactamente 28.
idx = pd.date_range("1985-01-01", "2013-12-31")
base = pd.Series(28.0, index=idx)
# Prueba 1: SST = MMM + 1,4 °C durante 84 días → DHW = 1,4 × 84 / 7 = 16,8
s = base.copy(); s["2013-01-01":"2013-03-25"] = 29.4
dhw_t, mmm_t = calcular_dhw(s)
assert mmm_t == 28.0 and abs(dhw_t["2013-03-25"] - 16.8) < 1e-9
# Prueba 2: ejemplo del artículo, cuatro semanas con anomalías de 1,3; 1,1; 1,2 y 1,4 °C → 5 °C-semanas
s2 = base.copy(); s2["2013-01-01":"2013-01-28"] = 28.0 + np.repeat([1.3, 1.1, 1.2, 1.4], 7)
assert abs(calcular_dhw(s2)[0]["2013-01-28"] - 5.0) < 1e-9
# Prueba 3: anomalías < 1 °C no acumulan
s3 = base.copy(); s3["2013-01-01":"2013-03-25"] = 28.9
assert calcular_dhw(s3)[0]["2013-03-25"] == 0
# Prueba 4: un hueco (NaN) dentro de la ventana anula el DHW (igual que el código en R)
s4 = s.copy(); s4["2013-02-01"] = np.nan
assert np.isnan(calcular_dhw(s4)[0]["2013-03-25"])
print("Pruebas sintéticas del cálculo de DHW: OK")

# %%
dhw_diario, mmm, resumen = {}, {}, []
for sitio in sitios.Site:
    dhw_diario[sitio], mmm[sitio] = calcular_dhw(sst[sitio])
    g = pd.DataFrame({"dhw": dhw_diario[sitio], "sst": sst[sitio]}).groupby(lambda d: d.year)
    r = g.agg(maxDHW=("dhw", "max"), maxSST=("sst", "max")).reset_index(names="Year")
    r.insert(0, "Site", sitio); resumen.append(r)
maxdhw = pd.concat(resumen, ignore_index=True)
maxdhw["parcial"] = maxdhw.Year == sst.index.max().year   # el último año está incompleto
maxdhw.to_csv(DATOS / "maxDHW_1982_2026.csv", index=False)
mmm_tabla = pd.Series(mmm, name="MMM_C").round(2)
print("Último año (parcial):", sst.index.max().date(), "| MMM de los 5 sitios de la Fig. 3a:")
print(mmm_tabla[["Cano_island", "Uva_Island", "Gorgona_Island", "Darwin_North_Anchorage", "Bahia_Banderas"]])

# %% [markdown]
# ## Validación contra los valores publicados (1982–2014)
#
# El artículo usó OISST v2 (*highres*); aquí se usa v2.1. Antes de extender la serie se compara el DHW máximo anual recalculado con el publicado en el repositorio del artículo (`Data/maxDHW.csv`). Las diferencias esperables son pequeñas, pero no nulas.

# %%
cmp = (maxdhw.merge(paper, on=["Site", "Year"], suffixes=("_nuevo", "_paper"))
       .query("1982 <= Year <= 2014").dropna(subset=["maxDHW_nuevo", "maxDHW_paper"]))
cmp["dif"] = cmp.maxDHW_nuevo - cmp.maxDHW_paper
cmp["dif_sst"] = cmp.maxSST_nuevo - cmp.maxSST_paper

def resumen_cmp(d):
    return pd.Series({"n": len(d), "r": d.maxDHW_nuevo.corr(d.maxDHW_paper),
                      "sesgo_medio": d.dif.mean(), "error_abs_medio": d.dif.abs().mean(),
                      "error_abs_max": d.dif.abs().max(), "dif_maxSST_media": d.dif_sst.mean()})

val = pd.concat({"34 sitios": resumen_cmp(cmp),
                 "5 sitios Fig. 3a": resumen_cmp(cmp[cmp.Site.isin(
                     ["Cano_island", "Uva_Island", "Gorgona_Island", "Darwin_North_Anchorage", "Bahia_Banderas"])])},
                axis=1).round(3)
val

# %%
#| label: fig-validacion
fig, ax = plt.subplots(1, 2, figsize=(9.5, 4.2), constrained_layout=True)
ax[0].scatter(cmp.maxDHW_paper, cmp.maxDHW_nuevo, s=8, alpha=.5, color="#213362")
lim = [0, max(cmp.maxDHW_paper.max(), cmp.maxDHW_nuevo.max()) * 1.05]
ax[0].plot(lim, lim, "k--", lw=.8); ax[0].set(xlim=lim, ylim=lim, xlabel="DHW máx. publicado (OISST v2), °C-semanas",
                                               ylabel="DHW máx. recalculado (OISST v2.1)", title="a. Todos los sitios y años")
ax[1].hist(cmp.dif, bins=50, color="#213362"); ax[1].axvline(0, color="k", lw=.8)
ax[1].set(xlabel="Recalculado − publicado, °C-semanas", ylabel="Sitios-año", title="b. Diferencias")
fig.savefig(IMAGENES / "validacion_dhw.png", dpi=200); plt.show()

# %%
# Valores citados en el texto del artículo. Nota: el texto dice «Santa Cruz, 27,71 en 1982», pero tanto el CSV
# publicado como este recálculo dan 0,32 en 1982 y 27,72 en 1983 (el pico del El Niño 1982–83 cae en 1983).
ref = [("Academy_Bay", 1983, 27.71, "texto: «1982»"), ("Academy_Bay", 1982, np.nan, "año que cita el texto"),
       ("Gorgona_Island", 1998, 20.47, ""), ("Malpelo_Island", 2010, 13.10, "")]
pd.DataFrame([(s, y, v, maxdhw.query("Site==@s and Year==@y").maxDHW.iloc[0],
               paper.query("Site==@s and Year==@y").maxDHW.iloc[0], nota) for s, y, v, nota in ref],
             columns=["Sitio", "Año", "Texto del artículo", "CSV del artículo", "Recalculado v2.1", "Nota"]).round(2)

# %% [markdown]
# ## Figura 3a actualizada: 1982–2026
#
# Misma estructura que el artículo: DHW máximo anual de los cinco arrecifes mejor representados, con las líneas de 4 y 8 °C-semanas (probable blanqueamiento y mortalidad, respectivamente; {cite:p}`liu2006`). Las franjas marcan los cuatro El Niño fuertes del periodo. **2026 es un año parcial** (datos hasta mediados de noviembre, los últimos 14 días preliminares) y se dibuja con símbolo vacío.

# %%
#| label: fig-3a
FIG3A = {  # sitio: (etiqueta, color del artículo)
    "Cano_island":            ("Estable térmica – Isla del Caño", "#8c2d04"),
    "Uva_Island":             ("Estable térmica – Isla Uva", "#feb24c"),
    "Gorgona_Island":         ("Afloramiento tropical – Isla Gorgona", "#fb6a4a"),
    "Darwin_North_Anchorage": ("Afloramiento ecuatorial – Isla Darwin", "#9e9ac8"),
    "Bahia_Banderas":         ("Estacional – Bahía de Banderas", "#a6d96a"),
}
EVENTOS = [(1982, 1983.5, "1982–83"), (1997, 1998.5, "1997–98"), (2015, 2016.5, "2015–16"), (2023, 2024.5, "2023–24")]
ultimo = int(maxdhw.Year.max())

def figura_3a(anio_fin, ruta=None):
    d = maxdhw[maxdhw.Site.isin(FIG3A) & (maxdhw.Year >= 1982) & (maxdhw.Year <= anio_fin)]
    ymax = max(28, 4 * np.ceil(d.maxDHW.max() / 4) + 4)   # holgura para las etiquetas de los El Niño
    fig, ax = plt.subplots(figsize=(11, 4.2), constrained_layout=True)
    for ini, fin, nombre in EVENTOS:
        if ini <= anio_fin:
            ax.axvspan(ini, fin, color="#fee8c8", alpha=.5, lw=0)
            ax.text((ini + fin) / 2, ymax * .965, f"El Niño\n{nombre}", ha="center", va="top", fontsize=7.5)
    for y in (4, 8): ax.axhline(y, ls=":", color="k", lw=1)
    for sitio, (etiqueta, color) in FIG3A.items():
        s = d[d.Site == sitio].sort_values("Year")
        completo = s[~s.parcial] if anio_fin == ultimo else s
        ax.plot(completo.Year, completo.maxDHW, color=color, lw=1.5, label=etiqueta)
        if anio_fin == ultimo:   # 2026 parcial: tramo discontinuo y símbolo vacío
            p = s.tail(2)
            ax.plot(p.Year, p.maxDHW, color=color, lw=1.5, ls="--")
            ax.plot(p.Year.iloc[-1], p.maxDHW.iloc[-1], "o", mfc="white", mec=color, ms=6)
    ax.set(xlim=(1981.5, anio_fin + (1.6 if anio_fin == ultimo else .5)), ylim=(0, ymax), xlabel="Año",
           ylabel="DHW máximo anual (°C-semanas)")
    ax.set_xticks(range(1982, anio_fin + 1, 2 if anio_fin > 2016 else 1)); ax.tick_params(axis="x", rotation=90)
    ax.set_yticks(range(0, int(ymax) + 1, 4))
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.2), ncol=3, frameon=False, fontsize=8)
    if anio_fin == ultimo:
        ax.text(ultimo + .35, ymax * .97, f"{ultimo}\nparcial\n(hasta\n{sst.index.max():%d-%m})", ha="left", va="top", fontsize=7.5)
    if ruta:
        fig.savefig(ruta.with_suffix(".png"), dpi=200); fig.savefig(ruta.with_suffix(".svg"))
    return fig

figura_3a(ultimo, IMAGENES / "fig3a_dhw_1982_2026"); plt.show()

# %% [markdown]
# ### Resultados: episodios posteriores a 2014
#
# Años en que cada sitio superó 4 y 8 °C-semanas, antes y después del periodo del artículo.

# %%
solo5 = maxdhw[maxdhw.Site.isin(FIG3A) & maxdhw.Year.between(1982, ultimo)].copy()
def episodios(d, umbral):
    return d[d.maxDHW >= umbral].groupby("Site").Year.apply(lambda a: ", ".join(f"{y}{'*' if y == ultimo else ''}" for y in a))
tabla = pd.DataFrame({"≥ 4 °C-sem.": episodios(solo5, 4), "≥ 8 °C-sem.": episodios(solo5, 8)}).reindex(FIG3A).fillna("—")
tabla.index = [FIG3A[s][0] for s in tabla.index]
tabla

# %%
nuevo = solo5[solo5.Year > 2014]
cima = nuevo.loc[nuevo.groupby("Site").maxDHW.idxmax(), ["Site", "Year", "maxDHW"]].round(1)
cima["Site"] = cima.Site.map(lambda s: FIG3A[s][0]); cima.columns = ["Sitio", "Año del máximo 2015–2026", "DHW máximo"]
cima.reset_index(drop=True)

# %% [markdown]
# ## Comparación independiente con CoralTemp (NOAA Coral Reef Watch)
#
# La validación anterior compara el mismo método con un producto casi idéntico. Para tener un contraste **independiente** se usa el DHW operativo de NOAA Coral Reef Watch (CoralTemp v3.1, rejilla de 5 km, desde 1985-04-01), que difiere de este cálculo en el producto de SST (fusión de satélites geoestacionarios y polares), en la resolución y en la climatología. Se lee del servidor ERDDAP de PacIOOS, que redistribuye ese producto; se piden solo los píxeles de los cinco sitios y se guardan en `data/coraltemp_dhw_diario_sitios.csv.gz` (en ejecuciones posteriores solo se piden los días nuevos y los últimos 14 días). No se descarga ningún archivo.

# %%
from concurrent.futures import ThreadPoolExecutor
import io, urllib.request

URL_CRW = "https://pae-paha.pacioos.hawaii.edu/erddap/griddap/dhw_5km.csv"
CACHE_CRW = DATOS / "coraltemp_dhw_diario_sitios.csv.gz"
CACHE_SST_CT = DATOS / "coraltemp_sst_hotspot_sitios.csv.gz"
SITIOS5 = list(FIG3A)

try:   # certificados de certifi (el Python de algunos entornos locales no trae los del sistema)
    import certifi, ssl; CTX_SSL = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX_SSL = None

def consulta_crw(consulta, intentos=8):
    for k in range(intentos):
        try:
            with urllib.request.urlopen(f"{URL_CRW}?{consulta}", timeout=90, context=CTX_SSL) as r:
                return pd.read_csv(io.StringIO(r.read().decode()), skiprows=[1])
        except Exception as e:
            err = e; time.sleep(min(60, 5 * (k + 1)))
    raise err

def pedir_crw(sitio, ini, fin, variables=("CRW_DHW",)):
    lat = float(sitios.set_index("Site").loc[sitio, "lat"])
    lon = float(sitios.set_index("Site").loc[sitio, "lon"]); lon = lon - 360 if lon > 180 else lon
    sel = f"%5B({ini}):1:({fin}T23:59:59Z)%5D%5B({lat}):1:({lat})%5D%5B({lon}):1:({lon})%5D"
    d = consulta_crw(",".join(f"{v}{sel}" for v in variables))
    d["Site"] = sitio; d["fecha"] = pd.to_datetime(d.time).dt.tz_localize(None).dt.normalize()
    return d[["fecha", "Site", *variables, "latitude", "longitude"]]

ultimo_crw = pd.Timestamp(consulta_crw("time%5B(last)%5D").time.iloc[0]).tz_localize(None).normalize()
BASE_REPO_PROPIO = "https://raw.githubusercontent.com/mromerot/cuaderno-resiliencia-arrecifes-etp/main"

def actualizar_cache_crw(ruta, variables, inicio):
    """Lee la caché (local o, en Colab, la del repositorio) y pide solo los días nuevos y los últimos 14."""
    cols = ["fecha", "Site", *variables, "latitude", "longitude"]
    if ruta.exists():
        cache = pd.read_csv(ruta, parse_dates=["fecha"])
    else:
        try: cache = pd.read_csv(f"{BASE_REPO_PROPIO}/data/{ruta.name}", parse_dates=["fecha"])
        except Exception: cache = pd.DataFrame(columns=cols)
    desde = (cache.fecha.max() - pd.Timedelta(days=14)) if len(cache) else pd.Timestamp(inicio)
    tareas = []
    for s in SITIOS5:
        for y in range(desde.year, ultimo_crw.year + 1):
            ini = max(desde, pd.Timestamp(f"{y}-01-01")); fin = min(ultimo_crw, pd.Timestamp(f"{y}-12-31"))
            if ini <= fin: tareas.append((s, ini.date().isoformat(), fin.date().isoformat(), tuple(variables)))
    if tareas:
        with ThreadPoolExecutor(5) as ex:
            nuevos = list(ex.map(lambda t: pedir_crw(*t), tareas))
        cache = pd.concat([cache[cache.fecha < desde], *nuevos]).drop_duplicates(["Site", "fecha"], keep="last")
        cache = cache.sort_values(["Site", "fecha"])
    cache.to_csv(ruta, index=False)
    return cache

cache_crw = actualizar_cache_crw(CACHE_CRW, ("CRW_DHW",), "1985-04-01")
crw = cache_crw.copy(); crw["Year"] = crw.fecha.dt.year
print("CoralTemp:", crw.fecha.min().date(), "→", crw.fecha.max().date(), "|", len(crw), "valores diarios,",
      crw.CRW_DHW.isna().sum(), "vacíos")

# %% [markdown]
# Se compara el DHW máximo anual de los cinco sitios. Para que 2026 sea comparable, de CoralTemp solo se usan los días hasta el último día de OISST.

# %%
crw_max = (crw[crw.fecha <= sst.index.max()].groupby(["Site", "Year"]).CRW_DHW.max()
           .rename("maxDHW_coraltemp").reset_index())
ct = (maxdhw[maxdhw.Site.isin(SITIOS5)].merge(crw_max, on=["Site", "Year"])
      .rename(columns={"maxDHW": "maxDHW_oisst"}))
ct["dif"] = ct.maxDHW_oisst - ct.maxDHW_coraltemp
ct["periodo"] = pd.cut(ct.Year, [1984, 1999, 2014, 2100], labels=["1985–1999", "2000–2014", "2015–2026"])

def res_ct(d):
    return pd.Series({"sitios-año": len(d), "r": d.maxDHW_oisst.corr(d.maxDHW_coraltemp),
                      "sesgo (OISST − CoralTemp)": d.dif.mean(), "error abs. medio": d.dif.abs().mean()})
tabla_ct = pd.concat([ct.groupby("periodo", observed=True).apply(res_ct, include_groups=False),
                      res_ct(ct).to_frame("Todo").T]).round(2)
print(tabla_ct)

umbrales = pd.DataFrame({u: {"OISST": int((ct.maxDHW_oisst >= u).sum()), "CoralTemp": int((ct.maxDHW_coraltemp >= u).sum()),
                             "ambos coinciden (%)": round(100 * ((ct.maxDHW_oisst >= u) == (ct.maxDHW_coraltemp >= u)).mean()),
                             "solo CoralTemp": int((~(ct.maxDHW_oisst >= u) & (ct.maxDHW_coraltemp >= u)).sum()),
                             "solo OISST": int(((ct.maxDHW_oisst >= u) & ~(ct.maxDHW_coraltemp >= u)).sum())}
                         for u in (4, 8)}).rename_axis("sitios-año con DHW ≥ (°C-sem.)", axis=1)
umbrales

# %%
#| label: fig-coraltemp
fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
colores = {"1985–1999": "#9e9ac8", "2000–2014": "#213362", "2015–2026": "#d95f02"}
for p, g in ct.groupby("periodo", observed=True):
    ax[0].scatter(g.maxDHW_coraltemp, g.maxDHW_oisst, s=16, alpha=.75, color=colores[p], label=p)
lim = [0, max(ct.maxDHW_coraltemp.max(), ct.maxDHW_oisst.max()) * 1.05]
ax[0].plot(lim, lim, "k--", lw=.8)
for y in (4, 8): ax[0].axhline(y, ls=":", color="gray", lw=.8); ax[0].axvline(y, ls=":", color="gray", lw=.8)
ax[0].set(xlim=lim, ylim=lim, xlabel="DHW máx. CoralTemp (NOAA CRW, 5 km), °C-semanas",
          ylabel="DHW máx. OISST v2.1 (este cuaderno)", title="a. Cinco sitios, 1985–2026")
ax[0].legend(frameon=False, fontsize=8)
m = ct.groupby("Year")[["maxDHW_oisst", "maxDHW_coraltemp"]].mean()
ax[1].plot(m.index, m.maxDHW_coraltemp, color="#d95f02", lw=1.6, label="CoralTemp (5 km)")
ax[1].plot(m.index, m.maxDHW_oisst, color="#213362", lw=1.6, label="OISST v2.1 (0,25°)")
ax[1].plot(m.index[-1], m.maxDHW_coraltemp.iloc[-1], "o", mfc="white", mec="#d95f02")
ax[1].plot(m.index[-1], m.maxDHW_oisst.iloc[-1], "o", mfc="white", mec="#213362")
ax[1].set(xlabel="Año", ylabel="DHW máximo anual, promedio de 5 sitios (°C-sem.)", title="b. Promedio de los cinco sitios")
ax[1].set_xticks(range(1985, m.index[-1] + 1, 5))   # una división cada 5 años
ax[1].legend(frameon=False, fontsize=8)
for a in ax:
    for sp in ("top", "right"): a.spines[sp].set_visible(False)
fig.savefig(IMAGENES / "comparacion_coraltemp.png", dpi=200); plt.show()

# %% [markdown]
# ### ¿De dónde viene la brecha? SST diaria y climatología (MMM)
#
# CoralTemp publica también su SST diaria y su *HotSpot* (SST − MMM, solo valores positivos). Con ellos se descompone la diferencia: (1) cuánto difieren las SST diarias; (2) qué MMM usa CoralTemp (se obtiene como SST − HotSpot en los días con HotSpot > 0 y resulta constante por sitio); y (3) si el método explica el DHW de CoralTemp cuando se le aplica a su propia SST. Estas series (2008–2026) se guardan en `data/coraltemp_sst_hotspot_sitios.csv.gz`.

# %%
cache_sst_ct = actualizar_cache_crw(CACHE_SST_CT, ("CRW_SST", "CRW_HOTSPOT", "CRW_SSTANOMALY"), "2008-01-01")
sst_ct = cache_sst_ct[cache_sst_ct.fecha <= sst.index.max()].pivot(index="fecha", columns="Site", values="CRW_SST")

# (1) SST diaria: OISST − CoralTemp, por periodo
d = (sst[SITIOS5] - sst_ct[SITIOS5]).dropna(how="all").stack().rename("dif").reset_index()
d.columns = ["fecha", "Site", "dif"]; d["periodo"] = np.where(d.fecha.dt.year <= 2014, "2008–2014", "2015–2026")
tabla_dsst = d.groupby(["Site", "periodo"]).dif.agg(sesgo="mean", desv="std").round(2).unstack().reindex(SITIOS5)

# (2) MMM implícito de CoralTemp frente al propio (1985–2012 con OISST)
hs = cache_sst_ct[cache_sst_ct.CRW_HOTSPOT > 0]
mmm_ct = (hs.CRW_SST - hs.CRW_HOTSPOT).groupby(hs.Site).agg(["median", "min", "max"])
tabla_mmm = pd.DataFrame({"MMM propio (OISST 1985–2012)": mmm_tabla[SITIOS5], "MMM de CoralTemp": mmm_ct["median"],
                          "variación del MMM de CoralTemp": mmm_ct["max"] - mmm_ct["min"]}).round(2)
tabla_mmm["diferencia (propio − CoralTemp)"] = (tabla_mmm.iloc[:, 0] - tabla_mmm.iloc[:, 1]).round(2)
print("SST diaria, OISST − CoralTemp (°C):"); print(tabla_dsst.to_string()); print("\nMMM (°C):"); print(tabla_mmm.to_string())

# %%
# (3) Sensibilidad: el mismo método con distinta SST y distinto MMM, frente al DHW máximo anual de CoralTemp
def dhw_con_mmm(serie, mmm_fijo):
    h = (serie - mmm_fijo).clip(lower=0); e = h.where(h.isna() | (h >= 1.0), 0.0)
    return (e / 7).rolling(VENTANA_DIAS, min_periods=VENTANA_DIAS).sum()

def max_anual(df):
    m = df.groupby(df.index.year).max().stack().rename("v").reset_index(); m.columns = ["Year", "Site", "v"]; return m

variantes = {
    "OISST + MMM propio (Figura 3a)":         pd.DataFrame({s: dhw_con_mmm(sst[s], mmm[s]) for s in SITIOS5}),
    "OISST + MMM de CoralTemp":               pd.DataFrame({s: dhw_con_mmm(sst[s], mmm_ct.loc[s, "median"]) for s in SITIOS5}),
    "SST de CoralTemp + MMM de CoralTemp":    pd.DataFrame({s: dhw_con_mmm(sst_ct[s], mmm_ct.loc[s, "median"]) for s in SITIOS5}),
}
ref = crw_max.rename(columns={"maxDHW_coraltemp": "ct"})
filas = []
for nombre, df in variantes.items():
    m = max_anual(df).merge(ref, on=["Year", "Site"]).query("Year >= 2009")   # 2008 queda incompleto por la ventana de 84 días
    m["dif"] = m.v - m.ct; m["periodo"] = np.where(m.Year <= 2014, "2009–2014", "2015–2026")
    for p, g in m.groupby("periodo"):
        filas.append((nombre, p, len(g), g.v.corr(g.ct), g.dif.mean(), g.dif.abs().mean()))
diag = pd.DataFrame(filas, columns=["Variante", "Periodo", "sitios-año", "r", "sesgo (variante − CoralTemp)", "error abs. medio"]).round(2)
diag

# %% [markdown]
# **Lectura.** (1) Las SST diarias de OISST y CoralTemp son casi iguales y su diferencia media cambia 0,14 °C o menos entre 2008–2014 y 2015–2026. (2) El MMM de CoralTemp es constante y entre 0,2 y 0,5 °C menor que el calculado aquí con OISST 1985–2012. (3) El método es idéntico: con la propia SST y el MMM de CoralTemp se reproduce su DHW (r = 1,00). Aplicar el MMM de CoralTemp a la SST de OISST invierte el signo de la brecha reciente pero sobrecorrige antes de 2015, de modo que la brecha depende de la combinación de MMM y SST diaria (el umbral de 1 °C la vuelve no lineal) y no queda explicada por una sola causa. Los umbrales de 4 y 8 °C-semanas se diseñaron para el DHW de CoralTemp, por lo que con OISST la Figura 3a es más conservadora.

# %% [markdown]
# ## Película de la anomalía de SST en el Pacífico Tropical Oriental
#
# Para ver de dónde viene el estrés térmico se anima la **anomalía de SST** (SST diaria menos la climatología mensual 1985–2012, interpolada por día) en la región 10° S–25° N, 125° O–70° O, **una imagen por semana** durante los dos periodos de El Niño posteriores al artículo: 2015–16 y 2023–2026 (hasta el último día disponible). Los datos salen del mismo repositorio en la nube: la climatología, del grupo `monthly`, y la SST, del grupo `daily`, un día por semana. Los marcadores son los cinco sitios de la Figura 3a. Las imágenes grises son tierra (celdas sin dato de OISST). Se necesita `ffmpeg` (ya viene en Colab; en local se instala con `imageio-ffmpeg`).

# %%
LAT_PTO, LON_PTO = slice(-10, 25), slice(235, 290)      # 125° O – 70° O (lon 0–360)
oisst_mensual = abrir_oisst_diario("monthly")

# Climatología mensual 1985–2012 de la región (12 mapas); se interpola por día entre los centros de mes.
clim_mensual = (oisst_mensual.sst_mean.squeeze("zlev").sel(lat=LAT_PTO, lon=LON_PTO, time=slice("1985-01-01", "2012-12-31"))
                .groupby("time.month").mean().compute(scheduler="threads", num_workers=8))

def clim_del_dia(fecha):
    x = fecha.dayofyear / (366 if fecha.is_leap_year else 365) * 12 - 0.5     # 0 = mitad de enero
    i0 = int(np.floor(x)) % 12; w = x - np.floor(x)
    return (1 - w) * clim_mensual.sel(month=i0 + 1).values + w * clim_mensual.sel(month=(i0 + 1) % 12 + 1).values

# Una imagen por semana: 2015–16 y 2023 hasta el último día disponible
fechas_peli = pd.DatetimeIndex(list(pd.date_range("2015-01-01", "2016-12-31", freq="7D")) +
                               list(pd.date_range("2023-01-01", sst.index.max(), freq="7D")))
sst_region = oisst.sst.squeeze("zlev").sel(lat=LAT_PTO, lon=LON_PTO)

def pedir_dia(f, intentos=4):
    for k in range(intentos):
        try: return sst_region.sel(time=f + pd.Timedelta(hours=12)).compute(scheduler="threads").values
        except Exception as e:
            if archivo_reemplazado(e): break
            time.sleep(5 * (k + 1))
    return leer_netcdf_noaa(f).sel(lat=LAT_PTO, lon=LON_PTO).values   # respaldo: archivo oficial

with ThreadPoolExecutor(8) as ex:
    anom_peli = np.stack([s - clim_del_dia(f) for s, f in zip(ex.map(pedir_dia, fechas_peli), fechas_peli)])
lat_r, lon_r = sst_region.lat.values, sst_region.lon.values
print(f"{len(fechas_peli)} imágenes semanales, rejilla {anom_peli.shape[1]}×{anom_peli.shape[2]}; "
      f"anomalía entre {np.nanmin(anom_peli):.1f} y {np.nanmax(anom_peli):.1f} °C")

# %%
import matplotlib.animation as animation
import matplotlib.patheffects as patheffects
try:
    import imageio_ffmpeg; plt.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    pass   # se usa el ffmpeg del sistema (Colab lo trae)

MARCAS = {s: (FIG3A[s][0].split("– ")[1], c) for s, (_, c) in FIG3A.items()}
lon_sitio = sitios.set_index("Site").lon; lat_sitio = sitios.set_index("Site").lat

def etiqueta_periodo(f):
    return "El Niño 2015–16" if f.year <= 2016 else ("El Niño 2023–24" if f.year <= 2024 else "")

def cuadro(i, ax, malla, titulo):
    ax.set_facecolor("#c9c9c9")
    malla.set_array(np.ma.masked_invalid(anom_peli[i]).ravel())
    f = fechas_peli[i]
    titulo.set_text(f"Anomalía de SST (OISST v2.1)   {f:%Y-%m-%d}   {etiqueta_periodo(f)}")

fig, ax = plt.subplots(figsize=(8, 5.6), constrained_layout=True)
malla = ax.pcolormesh(lon_r, lat_r, np.ma.masked_invalid(anom_peli[0]), cmap="RdBu_r", vmin=-3, vmax=3, shading="auto")
for s, (nombre, color) in MARCAS.items():
    ax.plot(lon_sitio[s], lat_sitio[s], "o", ms=7, mfc=color, mec="k", mew=1)
    ax.annotate(nombre, (lon_sitio[s], lat_sitio[s]), xytext=(5, 5), textcoords="offset points", fontsize=7,
                path_effects=[patheffects.withStroke(linewidth=2, foreground="white")])
ax.set(xlim=(235, 290), ylim=(-10, 25), xlabel="Longitud (°E, 0–360)", ylabel="Latitud (°N)")
ax.set_aspect("equal"); titulo = ax.set_title("", fontsize=10)
fig.colorbar(malla, ax=ax, shrink=.8, extend="both", label="Anomalía respecto a 1985–2012 (°C)")
cuadro(0, ax, malla, titulo)

RUTA_MP4 = IMAGENES / "pto_anomalia_sst_semanal.mp4"
try:
    anim = animation.FuncAnimation(fig, lambda i: cuadro(i, ax, malla, titulo), frames=len(fechas_peli))
    anim.save(RUTA_MP4, writer=animation.FFMpegWriter(fps=8, bitrate=1800, codec="libx264",
                                                      extra_args=["-pix_fmt", "yuv420p"]), dpi=110)
    print("Película guardada:", RUTA_MP4, f"({RUTA_MP4.stat().st_size / 1e6:.1f} MB)")
except Exception as e:
    print("No se pudo escribir el MP4 (¿falta ffmpeg?):", e)

# %%
# Fotograma fijo para el PDF: la semana con mayor anomalía media en la región durante 2023–24
i_pico = int(np.nanargmax([np.nanmean(a) if f.year in (2023, 2024) else -9 for a, f in zip(anom_peli, fechas_peli)]))
cuadro(i_pico, ax, malla, titulo); fig.savefig(IMAGENES / "pto_anomalia_fotograma.png", dpi=200)
print("Fotograma fijo:", fechas_peli[i_pico].date()); plt.close(fig)

# %%
#| label: fig-pelicula
# Una sola salida con dos formatos: el video MP4 (web y Jupyter) y el fotograma fijo (PDF, donde no se reproduce video).
import base64
from IPython.display import display
if RUTA_MP4.exists():
    mp4 = base64.b64encode(RUTA_MP4.read_bytes()).decode()
    png = base64.b64encode((IMAGENES / "pto_anomalia_fotograma.png").read_bytes()).decode()
    display({"text/html": f'<video controls loop muted playsinline style="width:100%" src="data:video/mp4;base64,{mp4}"></video>',
             "image/png": png, "text/plain": "Película MP4 de la anomalía de SST (ver images/pto_anomalia_sst_semanal.mp4)"}, raw=True)

# %% [markdown]
# ## Limitaciones
#
# - **Versión del producto.** El artículo usó OISST v2 y aquí se usa v2.1; la sección de validación cuantifica la diferencia.
# - **Resolución.** Un píxel de 0,25° (~28 km) no representa la variación local de arrecifes costeros ni la nubosidad o el afloramiento a escala fina.
# - **Umbrales.** Las líneas de 4 y 8 °C-semanas se definieron en sistemas estacionales y no son universales en el PTO (como advierte el artículo).
# - **Datos recientes.** Los últimos 14 días de la serie son preliminares y el último año está incompleto; el DHW máximo de 2026 puede subir.
# - **Fuente intermedia.** El repositorio Icechunk es un índice mantenido por la comunidad (`ocean-icechunks`); los valores provienen de los NetCDF oficiales de NOAA, que el cuaderno lee directamente cuando el índice queda desactualizado.
# - **Brecha con CoralTemp.** Desde 2015 el DHW calculado con OISST es sistemáticamente menor que el de CoralTemp (sección anterior); sus causas no se han aislado y la Figura 3a debe leerse como una estimación conservadora.
# - **Sin datos de coral.** Este cuaderno actualiza el estrés térmico; no extiende la cobertura coralina (que termina en 2014 en el artículo).
