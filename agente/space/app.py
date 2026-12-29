"""Demostración web del agente: formularios sobre las mismas herramientas de servidor_mcp.py.

Sin modelo de lenguaje: cada pestaña llama a una herramienta. También sirve como servidor MCP."""
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "agente" if (AQUI / "agente").exists() else AQUI.parent))
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

try:                       # ZeroGPU exige al menos una función decorada; nunca se llama y no gasta cuota
    import spaces

    @spaces.GPU
    def _sin_uso():
        return None
except ImportError:
    pass

import gradio as gr
import matplotlib.pyplot as plt
import nucleo as n
import pandas as pd
import servidor_mcp as s

SITIOS = sorted(n.sitios().Site)
AZUL, NARANJA = "#213362", "#d95f02"
REPO = "https://github.com/mromerot/cuaderno-resiliencia-arrecifes-etp"
SITIO = "https://mromerot.github.io/cuaderno-resiliencia-arrecifes-etp/"


def _con_errores(f, *a, **k):
    try:
        return f(*a, **k)
    except ValueError as e:
        raise gr.Error(str(e)) from e


def _ejes(ax, titulo):
    ax.set_title(titulo, loc="left", fontsize=10)
    for b in ("top", "right"):
        ax.spines[b].set_visible(False)


def figura_3a(hasta: str = "2026"):
    """Figura 3a: DHW máximo anual de cinco arrecifes del Pacífico Tropical Oriental. hasta: '2014' (artículo) o '2026' (actualización)."""
    return str(n.dibujar_figura_3a(int(hasta)))


def historia_sitio(sitio: str = "Gorgona_Island", umbral: float = 8):
    """DHW máximo anual de un arrecife, 1982–2026, y los años que alcanzan un umbral en °C-semanas."""
    v = pd.DataFrame(_con_errores(s.dhw_maximo_anual, [sitio])["valores"])
    e = _con_errores(s.episodios_estres, umbral, [sitio])
    fig, ax = plt.subplots(figsize=(10, 3.6), constrained_layout=True)
    ax.bar(v.anio, v.dhw_max, color=[NARANJA if d >= umbral else AZUL for d in v.dhw_max])
    ax.axhline(umbral, color="k", ls=":", lw=1)
    ax.set_ylabel("DHW máximo (°C-semanas)")
    _ejes(ax, f"{sitio.replace('_', ' ')}: años con DHW ≥ {umbral:g} en naranja ({v.anio.max()} es parcial)")
    plt.close(fig)
    anios = ", ".join(map(str, *e["anios_por_sitio"].values())) or "ninguno"
    return fig, f"**{e['casos']} de {e['sitios_anio']} años** alcanzan {umbral:g} °C-semanas: {anios}."


def contraste_coraltemp(sitio: str = "Gorgona_Island"):
    """Compara el DHW máximo anual de OISST y de CoralTemp (NOAA) en uno de los cinco sitios de la Figura 3a."""
    c = _con_errores(s.comparar_coraltemp, sitio)
    v, r = pd.DataFrame(c["valores"]), c["resumen"]
    fig, ax = plt.subplots(figsize=(10, 3.6), constrained_layout=True)
    ax.plot(v.anio, v.coraltemp, color=NARANJA, label="CoralTemp (5 km)")
    ax.plot(v.anio, v.oisst, color=AZUL, label="OISST v2.1 (0,25°)")
    ax.set_ylabel("DHW máximo (°C-semanas)")
    ax.legend(frameon=False)
    _ejes(ax, sitio.replace("_", " "))
    plt.close(fig)
    return fig, (f"Sesgo medio OISST − CoralTemp: **{r['sesgo (OISST − CoralTemp)']:.2f} °C-semanas** "
                 f"(r = {r['r']:.2f}). {c['nota']}")


def punto_nuevo(lat: float = 3.0, lon: float = -78.2, fecha_ini: str = "2023-08-01", fecha_fin: str = "2023-09-30"):
    """Calcula el DHW en cualquier punto del océano con OISST leída de la nube. Fechas AAAA-MM-DD, máximo 184 días."""
    try:
        dias = (pd.Timestamp(fecha_fin) - pd.Timestamp(fecha_ini)).days
    except ValueError as e:
        raise gr.Error("Escribe las fechas como AAAA-MM-DD.") from e
    if dias > 183:
        raise gr.Error("En esta demostración el periodo máximo es de 184 días.")
    d = _con_errores(s.dhw_en_punto, lat, lon, fecha_ini, fecha_fin)
    t = pd.read_csv(d["csv"], index_col=0, parse_dates=True)
    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True, constrained_layout=True)
    ax[0].plot(t.sst_C, color=AZUL)
    ax[0].axhline(d["mmm_C"], color="k", ls=":", lw=1)
    ax[0].set_ylabel("°C")
    _ejes(ax[0], f"SST diaria; línea punteada: máxima media mensual ({d['mmm_C']:.2f} °C)")
    ax[1].plot(t.dhw, color=NARANJA)
    ax[1].set_ylabel("°C-semanas")
    ax[1].set_ylim(bottom=0)
    _ejes(ax[1], "Calor acumulado (DHW)")
    plt.close(fig)
    p = d["pixel"]
    return fig, (f"DHW máximo: **{d['dhw_max']:.2f} °C-semanas** el {d['fecha_dhw_max']}, en el píxel "
                 f"{p['lat']}, {p['lon']}. Días con DHW ≥ 4: {d['dias_dhw_ge_4']}; ≥ 8: {d['dias_dhw_ge_8']}.")


def validar():
    """Recalcula el DHW de 34 arrecifes y lo compara con los valores publicados en 2020 (1982–2014)."""
    v = s.validar_reproduccion()["34_sitios"]
    return (f"**{int(v['n'])} sitios-año** comparados · r = **{v['r']:.3f}** · error absoluto medio "
            f"**{v['error_abs_medio']:.3f}** · error máximo **{v['error_abs_max']:.3f}** °C-semanas")


with gr.Blocks(title="Calor en arrecifes del Pacífico Tropical Oriental") as demo:
    gr.Markdown("# Calor acumulado en arrecifes del Pacífico Tropical Oriental, 1982–2026\n"
                "Grados-semana de calentamiento (DHW) en 34 arrecifes, con la temperatura del mar de NOAA OISST v2.1. "
                f"[Artículo]({SITIO}) · [Código]({REPO}) · [Estudio de 2020](https://doi.org/10.1111/gcb.15126)")
    with gr.Tab("Figura 3a"):
        hasta = gr.Radio(["2014", "2026"], value="2026", label="Hasta el año", info="2014: periodo del artículo. 2026: actualización, año parcial.")
        img = gr.Image(label="Figura 3a", show_label=False)
        gr.on([demo.load, hasta.change], figura_3a, hasta, img)
        b = gr.Button("Comprobar que se reproduce el estudio de 2020")
        b.click(validar, None, gr.Markdown())
    with gr.Tab("Un arrecife"):
        with gr.Row():
            a1 = gr.Dropdown(SITIOS, value="Gorgona_Island", label="Arrecife")
            a2 = gr.Slider(1, 20, value=8, step=1, label="Umbral (°C-semanas)", info="4: probable blanqueamiento. 8: probable mortalidad.")
        g, m = gr.Plot(show_label=False), gr.Markdown()
        gr.on([demo.load, a1.change, a2.release], historia_sitio, [a1, a2], [g, m])
    with gr.Tab("OISST frente a CoralTemp"):
        c1 = gr.Dropdown(n.SITIOS_FIG3A, value="Gorgona_Island", label="Arrecife")
        g2, m2 = gr.Plot(show_label=False), gr.Markdown()
        gr.on([demo.load, c1.change], contraste_coraltemp, c1, [g2, m2])
    with gr.Tab("Punto nuevo"):
        gr.Markdown("Aplica el método a cualquier punto del océano. Lee los datos de la nube: tarda entre medio minuto y varios minutos.")
        with gr.Row():
            p = [gr.Number(3.0, label="Latitud"), gr.Number(-78.2, label="Longitud"),
                 gr.Textbox("2023-08-01", label="Desde"), gr.Textbox("2023-09-30", label="Hasta")]
        b2 = gr.Button("Calcular", variant="primary")
        g3, m3 = gr.Plot(show_label=False), gr.Markdown()
        b2.click(punto_nuevo, p, [g3, m3], concurrency_limit=1)
    gr.Markdown("**Cómo leerlo.** El DHW mide exposición al calor, no daño observado. 2026 está incompleto. Desde 2015 "
                "OISST da valores menores que CoralTemp. Un píxel mide unos 28 km.")

if __name__ == "__main__":
    demo.launch(mcp_server=True)
