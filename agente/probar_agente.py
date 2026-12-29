# /// script
# requires-python = "==3.12.*"
# dependencies = ["mcp==1.30.0", "pandas==3.1.1"]
# ///
"""Pruebas del agente por el protocolo MCP real (stdio), contra valores ajenos al servidor.

uv run --script agente/probar_agente.py local   # sin red
uv run --script agente/probar_agente.py nube1   # nube, con el respaldo NetCDF
uv run --script agente/probar_agente.py nube2   # nube, solo Icechunk
"""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parent.parent


async def main(modo):
    async with stdio_client(StdioServerParameters(command="uv", args=["run", "--script", "agente/servidor_mcp.py"],
                                                  cwd=str(RAIZ))) as (r, w), ClientSession(r, w) as s:
        await s.initialize()

        async def ok(nombre, **a):
            x = await s.call_tool(nombre, a)
            assert not x.isError, (nombre, x.content)
            return x if nombre == "dibujar_figura_3a" else json.loads(x.content[0].text)

        async def falla(texto, nombre, **a):
            x = await s.call_tool(nombre, a)
            assert x.isError and texto in x.content[0].text, (nombre, x.content)

        await {"local": local, "nube1": nube1, "nube2": nube2}[modo](s, ok, falla)
    print(f"Pruebas «{modo}»: OK")


async def local(s, ok, falla):
    assert len((await s.list_tools()).tools) == 8
    recursos = (await s.list_resources()).resources
    assert len(recursos) == 6
    for x in recursos:
        assert len((await s.read_resource(x.uri)).contents[0].text) > 100, x.uri
    assert len((await s.list_prompts()).prompts) == 2
    print("inventario OK")

    assert len((await ok("listar_sitios"))["sitios"]) == 34
    # Valores publicados en 2020 y citados en el texto del artículo
    for sitio, anio, v in [("Gorgona Island", 1998, 20.47), ("Malpelo_Island", 2010, 13.10), ("academy_bay", 1983, 27.72)]:
        d = (await ok("dhw_maximo_anual", sitios=[sitio], anio_ini=anio, anio_fin=anio))["valores"][0]
        assert abs(d["dhw_max"] - v) <= 0.011, d
    # Conteos del artículo: 22 y 8 de 165; 24 y 11 de 60
    for u, a, z, casos, total in [(4, 1982, 2014, 22, 165), (8, 1982, 2014, 8, 165), (4, 2015, 2026, 24, 60), (8, 2015, 2026, 11, 60)]:
        e = await ok("episodios_estres", umbral=u, anio_ini=a, anio_fin=z)
        assert (e["casos"], e["sitios_anio"]) == (casos, total), e
    v = await ok("validar_reproduccion")
    t = v["34_sitios"]
    assert t["n"] == 1121 and t["r"] > 0.9995 and round(t["error_abs_medio"], 3) == 0.003 and round(t["error_abs_max"], 3) == 0.337, v
    assert v["dif_max_con_csv_versionado"] < 1e-4
    c = (await ok("comparar_coraltemp", anio_ini=2015))["resumen"]
    assert c["sesgo (OISST − CoralTemp)"] == -3.13 and c["error abs. medio"] == 3.64 and c["r"] == 0.82, c
    print("resultados del artículo OK")

    for anio in (2014, 2026):
        x = await ok("dibujar_figura_3a", anio_fin=anio)
        assert x.content[1].type == "image" and len(x.content[1].data) > 20000
    print("figura OK")

    with tempfile.TemporaryDirectory() as tmp:
        f = pd.date_range("1985-01-01", "2013-12-31")
        sst = pd.Series(28.0, index=f)
        sst["2013-01-01":"2013-03-25"] = 29.4                       # 1,4 × 84 / 7 = 16,8
        ruta = Path(tmp) / "sensor.csv"
        sst.rename_axis("fecha").rename("sst").to_csv(ruta)
        d = await ok("dhw_de_serie_propia", ruta_csv=str(ruta))
        assert d["dhw_max"] == 16.8 and d["fecha_dhw_max"] == "2013-03-25" and d["mmm_C"] == 28, d
        d = await ok("dhw_de_serie_propia", ruta_csv=str(ruta), mmm=28.2)   # 1,2 × 12
        assert d["dhw_max"] == 14.4, d
        sst.drop(pd.Timestamp("2013-02-01")).rename_axis("fecha").rename("sst").to_csv(ruta)
        d = await ok("dhw_de_serie_propia", ruta_csv=str(ruta))     # un hueco anula su ventana
        assert d["dias_ausentes"] == 1 and d["dhw_max"] < 16.8, d
        sst["2000":].rename_axis("fecha").rename("sst").to_csv(ruta)
        await falla("no cubre la climatología", "dhw_de_serie_propia", ruta_csv=str(ruta))
        (sst + 273.15).rename_axis("fecha").rename("sst").to_csv(ruta)
        await falla("°C", "dhw_de_serie_propia", ruta_csv=str(ruta))
    await falla("Sitio desconocido", "dhw_maximo_anual", sitios=["Atlantis"])
    await falla("CoralTemp solo", "comparar_coraltemp", sitio="Malpelo_Island")
    await falla("termina en", "dibujar_figura_3a", anio_fin=2030)
    await falla("731", "dhw_en_punto", lat=3, lon=-78, fecha_ini="2010-01-01", fecha_fin="2015-01-01")
    print("series propias y errores OK")


async def _gorgona(ok, ini, fin):
    """Trata Gorgona como punto nuevo y compara cada día con el método diario aplicado a la caché del repositorio."""
    c = pd.read_csv(RAIZ / "data/sitios_coordenadas.csv").set_index("Site").loc["Gorgona_Island"]
    d = await ok("dhw_en_punto", lat=float(c.lat), lon=float(c.lon) - 360, fecha_ini=ini, fecha_fin=fin)
    print(d)
    s = pd.read_csv(RAIZ / "data/sst_diaria_sitios.csv.gz", index_col=0, parse_dates=True).Gorgona_Island
    k = s["1985":"2012"]
    h = s - k.groupby(k.index.month).mean().max()
    ref = (h.where(h >= 1, 0) / 7).rolling(84).sum()[ini:fin]
    dif = (pd.read_csv(d["csv"], index_col=0, parse_dates=True).dhw - ref).abs()
    assert len(dif) == len(ref) and dif.notna().all() and dif.max() < 0.1, dif.describe()
    return d


async def nube1(s, ok, falla):   # meses que NOAA volvió a publicar: obliga a usar el respaldo
    d = await _gorgona(ok, "1998-01-10", "1998-01-25")
    assert d["dias_leidos_del_netcdf_oficial"] > 0


async def nube2(s, ok, falla):   # meses servidos por Icechunk
    await falla("tierra", "dhw_en_punto", lat=4.6, lon=-74.1, fecha_ini="2024-01-01", fecha_fin="2024-02-01")
    await _gorgona(ok, "2023-08-01", "2023-08-20")


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "local"))
