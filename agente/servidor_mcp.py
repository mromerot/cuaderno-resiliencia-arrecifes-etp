# /// script
# requires-python = "==3.12.*"
# dependencies = [
#   "mcp==1.30.0",
#   "icechunk==2.3.1",
#   "xarray==2026.9.0",
#   "zarr==3.4.2",
#   "dask==2026.8.0",
#   "pandas==3.1.1",
#   "numpy==2.5.5",
#   "matplotlib==3.11.2",
#   "h5netcdf==1.9.0",
#   "h5py==3.16.0",
#   "certifi",
# ]
# ///
"""Servidor MCP del cuaderno «Calor acumulado (DHW) en arrecifes del PTO, 1982–2026».

Sigue el esquema de Paper2Agent (Miao et al., 2026, doi:10.1038/s41586-026-11044-y):
herramientas (código del cuaderno), recursos (texto y datos) e instrucciones (flujos de trabajo).
Uso: uv run --script agente/servidor_mcp.py   (transporte stdio)
"""
import sys
from pathlib import Path
from typing import Annotated

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo as n
import pandas as pd
from mcp.server.fastmcp import FastMCP, Image
from pydantic import Field

mcp = FastMCP("arrecifes-etp", instructions=(
    "Agente del cuaderno sobre estrés térmico (DHW, °C-semanas) en 34 arrecifes del Pacífico Tropical Oriental, "
    "1982–2026. Toda cifra debe salir de una herramienta o un recurso. El último año es parcial. El DHW con OISST "
    "queda por debajo del de CoralTemp desde 2015. No hay datos de cobertura coralina posteriores a 2014: el DHW "
    "mide exposición a calor, no blanqueamiento ni mortalidad observados."))

FUENTE = "OISST v2.1 (NOAA); método: notebooks/01_dhw_oisst_arco.py"
Anio = Annotated[int, Field(ge=1982, le=2100)]


def _resumen_dhw(dhw, sst, mmm):
    d = dhw.dropna()
    if d.empty:
        raise ValueError("No hay ningún día con DHW: hacen falta 84 días seguidos con SST.")
    return {"mmm_C": round(mmm, 3), "dhw_max": round(float(d.max()), 2), "fecha_dhw_max": str(d.idxmax().date()),
            "sst_max_C": round(float(sst.max()), 2), "dias_dhw_ge_4": int((d >= 4).sum()),
            "dias_dhw_ge_8": int((d >= 8).sum()), "dias_con_dhw": len(d), "dias_sin_dhw": int(dhw.isna().sum()),
            "max_anual": {int(a): round(float(v), 2) for a, v in d.groupby(d.index.year).max().items()}}


def _guardar(nombre, **columnas):
    n.SALIDAS.mkdir(exist_ok=True)
    ruta = n.SALIDAS / nombre
    pd.DataFrame(columnas).rename_axis("fecha").round(4).to_csv(ruta)
    return str(ruta)


@mcp.tool()
def listar_sitios() -> dict:
    """Lista los 34 arrecifes con sus coordenadas (lon en -180..180) e indica los cinco de la Figura 3a."""
    s = n.sitios()
    return {"sitios": [{"sitio": r.Site, "lat": r.lat, "lon": round(r.lon - 360 if r.lon > 180 else r.lon, 4),
                        "figura_3a": r.Site in n.SITIOS_FIG3A} for r in s.itertuples()],
            "datos_hasta": str(n.sst_cache().index.max().date())}


@mcp.tool()
def dhw_maximo_anual(sitios: Annotated[list[str], Field(min_length=1, description="Nombres de listar_sitios")],
                     anio_ini: Anio = 1982, anio_fin: Anio = 2026) -> dict:
    """DHW máximo y SST máxima por año en sitios del cuaderno (resultado ya calculado y validado). Sin red."""
    nombres = [n.resolver_sitio(s) for s in sitios]
    m = n.maxdhw()
    d = m[m.Site.isin(nombres) & m.Year.between(anio_ini, anio_fin)]
    if d.empty:
        raise ValueError(f"Sin datos entre {anio_ini} y {anio_fin}; la serie va de 1982 a {m.Year.max()}.")
    return {"valores": [{"sitio": r.Site, "anio": r.Year, "dhw_max": round(r.maxDHW, 2), "sst_max_C": r.maxSST,
                         "parcial": bool(r.parcial)} for r in d.itertuples()], "unidad": "°C-semanas", "fuente": FUENTE}


@mcp.tool()
def episodios_estres(umbral: Annotated[float, Field(gt=0, description="°C-semanas; 4 = probable blanqueamiento, "
                                                    "8 = probable mortalidad")] = 8,
                     sitios: list[str] | None = None, anio_ini: Anio = 1982, anio_fin: Anio = 2026) -> dict:
    """Sitios-año cuyo DHW máximo alcanza un umbral, con conteo y porcentaje. Por defecto, los cinco de la Figura 3a. Sin red."""
    nombres = [n.resolver_sitio(s) for s in sitios] if sitios else n.SITIOS_FIG3A
    m = n.maxdhw()
    d = m[m.Site.isin(nombres) & m.Year.between(anio_ini, anio_fin)]
    if d.empty:
        raise ValueError(f"Sin datos entre {anio_ini} y {anio_fin}.")
    e = d[d.maxDHW >= umbral]
    return {"umbral": umbral, "sitios_anio": len(d), "casos": len(e), "porcentaje": round(100 * len(e) / len(d), 1),
            "anios_por_sitio": {s: e[e.Site == s].Year.tolist() for s in dict.fromkeys(nombres)},
            "anio_parcial": int(m[m.parcial].Year.max()), "fuente": FUENTE}


@mcp.tool()
def validar_reproduccion() -> dict:
    """Recalcula el DHW de los 34 sitios desde la SST diaria y lo compara con lo publicado en 2020 (1982–2014). Sin red."""
    sst = n.sst_cache()
    filas = []
    for s in n.sitios().Site:
        dhw, _ = n.nb["calcular_dhw"](sst[s])
        g = pd.DataFrame({"maxDHW": dhw, "maxSST": sst[s]}).groupby(sst.index.year).max()
        filas.append(g.rename_axis("Year").reset_index().assign(Site=s))
    nuevo = pd.concat(filas)
    paper = pd.read_csv(n.DATOS / "maxDHW_paper2020.csv", na_values="NA")
    c = (nuevo.merge(paper, on=["Site", "Year"], suffixes=("_nuevo", "_paper"))
         .query("1982 <= Year <= 2014").dropna(subset=["maxDHW_nuevo", "maxDHW_paper"]))
    c["dif"] = c.maxDHW_nuevo - c.maxDHW_paper
    c["dif_sst"] = c.maxSST_nuevo - c.maxSST_paper
    versionado = nuevo.merge(n.maxdhw(), on=["Site", "Year"])
    return {"34_sitios": n.nb["resumen_cmp"](c).round(4).to_dict(),
            "5_sitios_fig3a": n.nb["resumen_cmp"](c[c.Site.isin(n.SITIOS_FIG3A)]).round(4).to_dict(),
            "dif_max_con_csv_versionado": float((versionado.maxDHW_x - versionado.maxDHW_y).abs().max()),
            "referencia": "Romero-Torres et al. (2020), doi:10.1111/gcb.15126, maxDHW.csv V1.4"}


@mcp.tool()
def comparar_coraltemp(sitio: str | None = None, anio_ini: Annotated[int, Field(ge=1985)] = 1985,
                       anio_fin: Anio = 2026) -> dict:
    """Contrasta el DHW máximo anual de OISST con el de CoralTemp (NOAA CRW, 5 km). Solo los cinco sitios de la Figura 3a. Sin red."""
    nombres = [n.resolver_sitio(sitio)] if sitio else n.SITIOS_FIG3A
    if not set(nombres) <= set(n.SITIOS_FIG3A):
        raise ValueError(f"CoralTemp solo se comparó en {n.SITIOS_FIG3A}.")
    crw = n.coraltemp()
    crw = crw[crw.fecha <= n.sst_cache().index.max()]
    crw = crw.groupby(["Site", crw.fecha.dt.year.rename("Year")]).CRW_DHW.max().rename("maxDHW_coraltemp").reset_index()
    m = n.maxdhw()
    c = (m[m.Site.isin(nombres) & m.Year.between(anio_ini, anio_fin)].merge(crw, on=["Site", "Year"])
         .rename(columns={"maxDHW": "maxDHW_oisst"}))
    if len(c) < 2:
        raise ValueError("Hacen falta al menos dos sitios-año para comparar.")
    c["dif"] = c.maxDHW_oisst - c.maxDHW_coraltemp
    sal = {"resumen": n.nb["res_ct"](c).round(2).to_dict(),
           "nota": "Desde 2015 OISST queda por debajo de CoralTemp; la causa se explica solo en parte (ver recurso articulo)."}
    if sitio:
        sal["valores"] = [{"anio": r.Year, "oisst": round(r.maxDHW_oisst, 2), "coraltemp": round(r.maxDHW_coraltemp, 2)}
                          for r in c.itertuples()]
    return sal


@mcp.tool()
def dibujar_figura_3a(anio_fin: Annotated[int, Field(ge=1983, le=2100)] = 2026) -> list:
    """Dibuja la Figura 3a con el código del cuaderno. anio_fin=2014 da el periodo del artículo; 2026, la actualización. Sin red."""
    if anio_fin > int(n.maxdhw().Year.max()):
        raise ValueError(f"La serie termina en {n.maxdhw().Year.max()}.")
    ruta = n.dibujar_figura_3a(anio_fin)
    return [f"Figura guardada en {ruta}", Image(path=str(ruta))]


@mcp.tool()
def dhw_en_punto(lat: Annotated[float, Field(ge=-90, le=90)], lon: Annotated[float, Field(ge=-180, le=360)],
                 fecha_ini: str, fecha_fin: str) -> dict:
    """Aplica el método a CUALQUIER punto del océano leyendo OISST de la nube (máx. 731 días; de 1 a 3 minutos por año). Requiere red.

    Fechas AAAA-MM-DD. El MMM (1985–2012) sale de las medias mensuales: en los 34 sitios difiere menos de
    0,002 °C del cálculo diario del cuaderno. Fuera del PTO los umbrales de 4 y 8 no se han evaluado aquí."""
    ini, fin = pd.Timestamp(fecha_ini), pd.Timestamp(fecha_fin)
    if ini > fin or (fin - ini).days > 730:
        raise ValueError("fecha_ini debe ser anterior a fecha_fin y el periodo no puede pasar de 731 días.")
    desde = ini - pd.Timedelta(days=n.nb["VENTANA_DIAS"] - 1)
    if desde < pd.Timestamp("1981-09-01"):
        raise ValueError("OISST empieza el 1981-09-01 y hacen falta 84 días previos: usa fecha_ini >= 1981-11-23.")
    ultimo = n.ultimo_dia_nube()
    if fin > ultimo:
        raise ValueError(f"OISST llega hasta {ultimo.date()}.")
    lon360 = lon % 360
    mmm, plat, plon = n.mmm_mensual(lat, lon360)
    sst, prel, directos = n.sst_diaria_nube(lat, lon360, desde, fin)
    sst = sst.reindex(pd.date_range(desde, fin))          # un día ausente queda como NaN y anula su ventana
    dhw = n.nb["dhw_con_mmm"](sst, mmm)[ini:]
    csv = _guardar(f"dhw_punto_{plat:.3f}_{plon:.3f}_{ini.date()}_{fin.date()}.csv", sst_C=sst[ini:], dhw=dhw)
    return {**_resumen_dhw(dhw, sst[ini:], mmm), "pixel": {"lat": round(plat, 3), "lon": round(plon - 360 if plon > 180 else plon, 3)},
            "dias_preliminares": int(prel[ini:].sum()), "dias_leidos_del_netcdf_oficial": directos, "csv": csv, "fuente": FUENTE}


@mcp.tool()
def dhw_de_serie_propia(ruta_csv: Annotated[str, Field(description="CSV local con una fila por día")],
                        columna_fecha: str = "fecha", columna_sst: str = "sst",
                        mmm: Annotated[float | None, Field(description="MMM en °C, si ya se conoce")] = None,
                        clim_ini: int = 1985, clim_fin: int = 2012) -> dict:
    """Aplica el método a una serie diaria propia de SST en °C (p. ej. un sensor). Sin red.

    Sin mmm, la serie debe cubrir completa la climatología clim_ini–clim_fin. Los días ausentes anulan su ventana de 84 días."""
    t = pd.read_csv(ruta_csv)
    faltan = {columna_fecha, columna_sst} - set(t.columns)
    if faltan:
        raise ValueError(f"Faltan columnas {sorted(faltan)}; el archivo tiene {list(t.columns)}.")
    s = pd.Series(pd.to_numeric(t[columna_sst]).values.astype(float),
                  index=pd.DatetimeIndex(pd.to_datetime(t[columna_fecha])).normalize()).sort_index()
    if s.index.has_duplicates:
        raise ValueError("Hay más de un valor por día: promedia primero a escala diaria.")
    if s.min() < -3 or s.max() > 45:
        raise ValueError(f"SST entre {s.min():.1f} y {s.max():.1f}: ¿seguro que está en °C?")
    s = s.reindex(pd.date_range(s.index.min(), s.index.max()))
    if mmm is not None:
        dhw = n.nb["dhw_con_mmm"](s, mmm)
        clima = "MMM dado por el usuario"
    else:
        if clim_ini > clim_fin or s.index.min() > pd.Timestamp(clim_ini, 1, 1) or s.index.max() < pd.Timestamp(clim_fin, 12, 31):
            raise ValueError(f"La serie ({s.index.min().date()} a {s.index.max().date()}) no cubre la climatología "
                             f"{clim_ini}–{clim_fin}. Da un mmm u otro periodo.")
        dhw, mmm = n.nb["calcular_dhw"](s, (clim_ini, clim_fin))
        clima = f"{clim_ini}–{clim_fin}"
    csv = _guardar(f"dhw_{Path(ruta_csv).stem}.csv", sst_C=s, dhw=dhw)
    return {**_resumen_dhw(dhw, s, float(mmm)), "climatologia": clima, "dias_ausentes": int(s.isna().sum()), "csv": csv}


def _recurso(uri, ruta, descripcion, tipo="text/markdown"):
    @mcp.resource(uri, name=uri.split("://")[1], description=descripcion, mime_type=tipo)
    def leer() -> str:
        return (n.RAIZ / ruta).read_text(encoding="utf-8")


_recurso("etp://articulo", "article.md", "Texto completo: método, resultados, contraste con CoralTemp y limitaciones")
_recurso("etp://metodo", "notebooks/01_dhw_oisst_arco.py", "Código fuente del cuaderno", "text/x-python")
_recurso("etp://referencias", "references.bib", "Bibliografía (BibTeX)", "text/plain")
_recurso("etp://datos/maxdhw", "data/maxDHW_1982_2026.csv", "DHW y SST máximos anuales, 34 sitios", "text/csv")
_recurso("etp://datos/maxdhw-2020", "data/maxDHW_paper2020.csv", "DHW publicado en 2020 (1982–2014)", "text/csv")
_recurso("etp://datos/sitios", "data/sitios_coordenadas.csv", "Coordenadas de los 34 sitios (lon 0–360)", "text/csv")


@mcp.prompt()
def reproducir_articulo() -> str:
    """Comprueba la reproducción del artículo y actualiza la Figura 3a."""
    return ("1. validar_reproduccion: informa n, r y error absoluto medio y máximo.\n"
            "2. dibujar_figura_3a con anio_fin=2014 y luego con el valor por defecto.\n"
            "3. episodios_estres con umbral 4 y 8, para 1982–2014 y 2015–2026.\n"
            "4. comparar_coraltemp para 2015–2026.\n"
            "5. Resume qué se reproduce, qué cambia y las limitaciones; señala que el último año es parcial.")


@mcp.prompt()
def analizar_punto_nuevo(lat: str, lon: str, fecha_ini: str, fecha_fin: str) -> str:
    """Aplica el método a un punto que no está en el artículo."""
    return (f"1. dhw_en_punto con lat={lat}, lon={lon}, de {fecha_ini} a {fecha_fin}. Si es tierra, propón un punto mar adentro y pregunta.\n"
            "2. Con listar_sitios ubica el arrecife del cuaderno más cercano y compáralo con dhw_maximo_anual.\n"
            "3. Interpreta con los umbrales de 4 y 8 °C-semanas como riesgo probable, nunca como daño observado, y di "
            "que con OISST la cifra puede ser menor que con CoralTemp desde 2015.")


if __name__ == "__main__":
    mcp.run()
