---
title: Calor acumulado (DHW) en arrecifes del Pacífico Tropical Oriental, 1982–2026
subtitle: Actualización de la Figura 3a de Romero-Torres et al. (2020) con OISST v2.1 en la nube (ARCO)
description: Recalcula los grados-semana de calentamiento (DHW) de arrecifes del Pacífico Tropical Oriental leyendo OISST v2.1 desde un repositorio Icechunk en la nube, sin descargar archivos.
date: 2026-11-21
tags:
  - arrecifes coralinos
  - estrés térmico
  - DHW
  - OISST
  - ARCO
thumbnail: images/fig3a_dhw_1982_2026.png
abstract: |
  Romero-Torres et al. (2020) mostraron que la cobertura coralina del Pacífico Tropical Oriental (PTO) no declinó entre 1970 y 2014 pese a caídas temporales tras los El Niño de 1982–83 y 1997–98, y que el calor acumulado, medido con los grados-semana de calentamiento (DHW), explicó el 31 % de la variación anual de la cobertura. Este cuaderno actualiza hasta noviembre de 2026 el DHW máximo anual de los cinco arrecifes mejor representados (Figura 3a del artículo), con la temperatura superficial del mar (SST) de NOAA OISST v2.1 leída directamente desde la nube en formato Icechunk/Zarr (ARCO), sin descargar archivos. El cálculo reproduce los valores publicados de 1982–2014 (1 121 sitios-año, r = 1,000, error absoluto medio de 0,003 °C-semanas). Entre 2015 y 2026 los cinco sitios acumularon 11 casos de DHW ≥ 8 °C-semanas en 60 sitios-año (18 %), frente a 8 en 165 (5 %) en 1982–2014, y en 2026 —año aún incompleto— cuatro de los cinco ya lo superan. Frente al DHW operativo de NOAA Coral Reef Watch (CoralTemp, 5 km), el cálculo con OISST coincide hasta 2014 (sesgo medio de −0,04 °C-semanas) pero queda por debajo desde 2015 (sesgo de −3,1 y error absoluto medio de 3,6 en 60 sitios-año): CoralTemp supera 8 °C-semanas en 23 de esos 60 casos y OISST en 11. El método es idéntico (con la SST y el MMM de CoralTemp se reproduce su DHW con r = 1,00); la brecha combina un MMM de CoralTemp entre 0,2 y 0,5 °C menor con diferencias de SST diaria, sin que se haya podido separar cada efecto. Por eso las cifras con OISST deben leerse como una estimación conservadora. Una película semanal de la anomalía de SST (2015–16 y 2023–2026) muestra el origen oceánico del calentamiento. Estos resultados describen estrés térmico, no mortalidad: el artículo original no tiene datos de cobertura coralina posteriores a 2014.
summary: |
  Se actualiza hasta 2026 el calor acumulado (DHW) de cinco arrecifes del Pacífico Tropical Oriental con datos de SST leídos desde la nube, sin descargas.
keypoints:
  - El cálculo en Python con OISST v2.1 reproduce el DHW publicado en 2020 para 1982–2014 (r = 1,000)
  - La SST se lee desde un repositorio Icechunk en la nube, sin descargar archivos
  - En 2015–2026 el DHW ≥ 8 °C-semanas fue más frecuente que en 1982–2014 en los cinco sitios analizados
  - Contra el DHW de CoralTemp (NOAA CRW), el cálculo con OISST coincide hasta 2014 pero subestima el estrés desde 2015 (sesgo de −3,1 °C-semanas)
  - La brecha no viene del método (idéntico) ni de una discontinuidad de SST en 2015, sino de un MMM de CoralTemp entre 0,2 y 0,5 °C menor combinado con diferencias de SST diaria
  - Una película semanal de la anomalía de SST se genera en el cuaderno, también desde la nube
  - 2026 está incompleto y sus últimos 14 días son preliminares
data_availability: |
  La SST se lee en tiempo de ejecución del repositorio [Icechunk de OISST v2.1](https://source.coop/ocean-icechunks/noaa-oisst) (acceso anónimo); los valores provienen de los NetCDF oficiales de NOAA ([doi:10.25921/RE9P-PT57](https://doi.org/10.25921/RE9P-PT57)). El DHW, la SST y el HotSpot de CoralTemp (NOAA Coral Reef Watch, versión 3.1, 5 km) se leen del servidor ERDDAP de [PacIOOS](https://pae-paha.pacioos.hawaii.edu/erddap/griddap/dhw_5km.html), que lo redistribuye. Las coordenadas de los sitios y el DHW publicado en 2020 se tomaron del repositorio del artículo ([anampc/ETP_reef_resilience](https://github.com/anampc/ETP_reef_resilience/tree/V1.4), etiqueta V1.4). La serie diaria de SST por sitio, el DHW diario de CoralTemp por sitio, el DHW máximo anual recalculado, la SST y el HotSpot de CoralTemp por sitio, la película (`images/pto_anomalia_sst_semanal.mp4`) y sus figuras se guardan en `data/` e `images/`.
acknowledgments: |
  Datos de temperatura: NOAA National Centers for Environmental Information (OISST v2.1) y NOAA Coral Reef Watch (CoralTemp), este último redistribuido por PacIOOS. Acceso en la nube: repositorio Icechunk de la comunidad *ocean-icechunks* en Source Cooperative. Los datos de sitios y el método provienen del trabajo de Romero-Torres et al. (2020) y de su repositorio abierto. Plantilla de la Subdirección para el Conocimiento del Riesgo de la UNGRD.
---

:::{iframe} plancton.html
:class: banner-plancton
:title: Banner animado: plancton a la deriva
:width: 100%
:::

## Stack

```text
Herramienta principal: Python 3.12 con xarray, icechunk y pandas
Datos base:            NOAA OISST v2.1 (SST diaria, 0,25°) en Icechunk/Zarr
Contraste:             NOAA Coral Reef Watch CoralTemp v3.1 (DHW, 5 km) vía ERDDAP
Escenarios:            No aplica (serie histórica 1981–2026)
Punto de análisis:     34 sitios coralinos del Pacífico Tropical Oriental
Ejecución recomendada: Google Colab con runtime CPU (~12 min la primera vez)
```

# Contexto y objetivo

Los arrecifes coralinos del Pacífico Tropical Oriental (PTO) se han recuperado de El Niño, pero esa capacidad depende de condiciones que están cambiando. Romero-Torres et al. [-@romerotorres2020] reunieron 44 años (1970–2014) de cobertura coralina viva: la cobertura cayó de forma abrupta tras el El Niño de 1982–83 y menos tras el de 1997–98, no hubo una disminución neta y la recuperación tomó a menudo entre 10 y 15 años. El calor acumulado, medido con los grados-semana de calentamiento (DHW, *degree heating weeks*), explicó el 31 % de la variación anual de la cobertura.

**Por qué se recuperaron.** La evidencia apunta a tres condiciones. La primera es el tiempo entre eventos severos: hace unos 4 000 años, una mayor variabilidad de El Niño se asoció a una pausa de 2 500 años en el crecimiento de estos arrecifes [@toth2012]. La segunda es que los corales sobrevivientes resistieron mejor: en isla Uva, *Pocillopora* perdió solo el 16,2 % de su cobertura en 1997–98 y en 2015–16, y aumentó su asociación con el alga simbionte *Durusdinium glynnii*, tolerante al calor [@palaciocastro2023]. La tercera es que el daño fue desigual entre lugares.

**Cómo cambia el riesgo según el régimen oceanográfico.** El artículo original distingue sitios térmicamente estables, de afloramiento tropical, de afloramiento ecuatorial y estacionales. El afloramiento puede amortiguar el calor, como en el golfo de Panamá en 2016 [@randall2020], pero también trae agua fría y floraciones de algas asociadas a mortandad, como en bahía Culebra en 2009 [@palmer2022]. Los cinco sitios de este cuaderno cubren los cuatro regímenes.

**Si puede sostenerse.** Después de 2014 ocurrieron dos El Niño intensos (2015–16 y 2023–24). En 2023, la mortalidad en Huatulco, México, pasó del 50 % y alcanzó el 93 % [@lopezperez2024]. Con calor severo más frecuente se acorta el tiempo de recuperación, así que la resiliencia observada hasta 2014 no garantiza la futura. La revisión completa está en el artículo [Arrecifes del Pacífico Tropical Oriental: por qué se recuperaron tras El Niño y si podrán seguir haciéndolo](https://mromerot.github.io/oceano/resiliencia-arrecifes-pto).

**Objetivo.** Este cuaderno aporta la parte térmica de esa pregunta: actualiza hasta 2026 la Figura 3a del artículo, el DHW máximo anual de los cinco arrecifes mejor representados, con una metodología *Analysis-Ready, Cloud-Optimized* (ARCO). Cualquier persona puede repetir el cálculo en Google Colab leyendo la SST desde la nube, sin descargar archivos. Antes de extender la serie se comprueba que el cálculo reproduce lo publicado.

# Datos de entrada

**Temperatura superficial del mar.** NOAA OISST v2.1 (AVHRR) es un análisis diario de SST con rejilla de 0,25° desde el 1 de septiembre de 1981 [@huang2021; @huang2020data]. El cuaderno [`01_dhw_oisst_arco.ipynb`](./notebooks/01_dhw_oisst_arco.ipynb) lo abre desde un repositorio [Icechunk](https://icechunk.io) público en Source Cooperative, cuyo grupo diario referencia los NetCDF oficiales de NOAA en AWS. Cada día es un *chunk* global, de modo que extraer la serie de 34 sitios entre 1981 y 2026 requiere leer unos 16 500 días (cerca de 12 minutos) y produce un archivo de menos de 1 MB.

```{list-table} Resumen de las fuentes de datos
:header-rows: 1
:name: tab-datos

* - Característica
  - Detalle
* - SST
  - NOAA OISST v2.1, diaria, 0,25°; 1981-09-01 a 2026-11-16 (16 513 días, sin huecos)
* - Acceso
  - Icechunk en `data.source.coop`, anónimo; lectura por *chunks*, sin descarga
* - Datos recientes
  - Los últimos 14 días (3–16 de noviembre de 2026) están marcados como preliminares por NOAA
* - Contraste independiente
  - DHW diario de CoralTemp v3.1 (NOAA CRW), 5 km, 1985-04-01 a 2026-11-21, vía ERDDAP de PacIOOS; solo los píxeles de los cinco sitios
* - Sitios
  - 34 coordenadas del repositorio del artículo (V1.4); cada una toma el píxel que la contiene
* - Referencia de validación
  - `maxDHW.csv` del repositorio del artículo (OISST v2, 1982–2014)
```

# Metodología

El DHW se calcula como en el artículo original, que sigue a NOAA Coral Reef Watch [@liu2006]. Para cada sitio: (1) se obtiene la climatología mensual de SST de 1985 a 2012 y se toma la mayor media mensual como *máxima media mensual* (MMM); (2) el *HotSpot* diario es la SST menos el MMM y solo se conservan los valores iguales o superiores a 1 °C; (3) el DHW es la suma de los HotSpots de los últimos 84 días (12 semanas) dividida entre 7 [](#dhw); y (4) se toma el máximo anual.

```{math}
:label: dhw

\mathrm{DHW}_t = \frac{1}{7}\sum_{i=0}^{83} H_{t-i}, \qquad
H_t = (T_t - \mathrm{MMM})\cdot \mathbf{1}[T_t - \mathrm{MMM} \ge 1 ^{\circ}\mathrm{C}]
```

donde $T_t$ es la SST diaria del sitio y $\mathbf{1}[\cdot]$ vale 1 si se cumple la condición y 0 si no. La función se probó con casos sintéticos de resultado conocido, incluido el ejemplo del artículo (cuatro semanas con anomalías de 1,3; 1,1; 1,2 y 1,4 °C acumulan 5 °C-semanas), y con un hueco de datos, que anula el DHW como en el código original en R. Las líneas de 4 y 8 °C-semanas indican, respectivamente, probable blanqueamiento y probable mortalidad por estrés térmico [@liu2006].

# Resultados e interpretación

## Validación contra lo publicado

Para 1982–2014, el DHW máximo anual recalculado con OISST v2.1 coincide con el publicado en 2020 con OISST v2: en 1 121 sitios-año la correlación es 1,000, el error absoluto medio es de 0,003 °C-semanas y la mayor diferencia es de 0,337 °C-semanas ([Figura %s](#validacion)). En los cinco sitios de la Figura 3a (165 sitios-año) el error absoluto medio es de 0,001 y la mayor diferencia, de 0,149 °C-semanas.

```{figure} #fig-validacion
:name: validacion

Comparación del DHW máximo anual publicado (OISST v2) y el recalculado en este cuaderno (OISST v2.1), 1982–2014, 34 sitios. **a** Dispersión con la línea 1:1. **b** Histograma de las diferencias.
```

La validación también reveló una discrepancia en el texto del artículo original: se menciona «Isla Santa Cruz, DHW = 27,71 en 1982», pero tanto el CSV publicado como este recálculo dan 0,32 °C-semanas en 1982 y 27,72 en 1983 para Academy Bay (Santa Cruz). El valor corresponde al pico del El Niño 1982–83, que cae en 1983, de modo que el año del texto parece un error tipográfico. Los otros valores citados (Gorgona 1998 = 20,47 y Malpelo 2010 = 13,10) coinciden.

## Figura 3a actualizada

```{figure} #fig-3a
:name: dhw-3a

DHW máximo anual de cinco arrecifes del PTO, 1982–2026, con las líneas de 4 y 8 °C-semanas. Las franjas marcan cuatro El Niño fuertes. El símbolo vacío de 2026 indica que el año está incompleto (datos hasta el 16 de noviembre; los últimos 14 días son preliminares).
```

La [Figura %s](#dhw-3a) conserva los picos de 1983 y 1998 del artículo: en Isla Darwin el DHW llegó a 24,9 y 26,9 °C-semanas, y en Isla Gorgona a 20,1 y 20,5. En los años posteriores a 2014 se observan tres rasgos.

1. **El Niño 2015–16.** Fue moderado en estos cinco sitios: el DHW máximo fue de 10,2 en Isla Gorgona (2015) y de 8,9 en Isla Darwin (2016), muy inferior a los picos de 1983 y 1998.
2. **2023–2026.** Isla Gorgona superó 8 °C-semanas cuatro años seguidos (11,7; 13,0; 8,2 y 16,7, este último de un año incompleto); en 1982–2014 lo había hecho, como máximo, dos años consecutivos (1997 y 1998).
3. **2026.** Con datos hasta mediados de noviembre, cuatro de los cinco sitios ya superan 8 °C-semanas: Bahía de Banderas (17,2), Isla Gorgona (16,7), Isla Darwin (12,8) e Isla Uva (11,4). Para Bahía de Banderas es la primera vez en la serie que alcanza ese umbral. Los máximos de Bahía de Banderas e Isla Uva ocurrieron en septiembre y el de Isla Gorgona en octubre, es decir, con datos ya finales.

En conjunto, los cinco sitios registraron DHW ≥ 4 °C-semanas en 22 de 165 sitios-año (13 %) entre 1982 y 2014 y en 24 de 60 (40 %) entre 2015 y 2026; para DHW ≥ 8 °C-semanas, 8 de 165 (5 %) y 11 de 60 (18 %). El periodo 2015–2026 incluye el año 2026 todavía incompleto, de modo que estas proporciones pueden aumentar.

## Contraste con el DHW de CoralTemp

La validación anterior compara el mismo método con un producto casi idéntico. Como contraste independiente se usó el DHW operativo de NOAA Coral Reef Watch (CoralTemp v3.1), que se calcula con otro producto de SST (fusión de satélites geoestacionarios y polares), a 5 km y con otra climatología. Se compararon los DHW máximos anuales de los cinco sitios entre 1985 y 2026 (210 sitios-año; en 2026, solo hasta el 16 de noviembre en ambos productos). La [Figura %s](#coraltemp) y la [Tabla %s](#tab-coraltemp) muestran el resultado.

```{figure} #fig-coraltemp
:name: coraltemp

DHW máximo anual de los cinco sitios con OISST v2.1 (este cuaderno) y con CoralTemp (NOAA CRW). **a** Dispersión por sitio-año, con la línea 1:1 y los umbrales de 4 y 8 °C-semanas. **b** Promedio de los cinco sitios; el símbolo vacío de 2026 indica año incompleto.
```

```{list-table} Comparación del DHW máximo anual: OISST v2.1 frente a CoralTemp (cinco sitios)
:header-rows: 1
:name: tab-coraltemp

* - Periodo
  - Sitios-año
  - r
  - Sesgo (OISST − CoralTemp), °C-sem.
  - Error absoluto medio, °C-sem.
* - 1985–1999
  - 75
  - 0,95
  - −0,04
  - 0,70
* - 2000–2014
  - 75
  - 0,76
  - −0,04
  - 0,99
* - 2015–2026
  - 60
  - 0,82
  - −3,13
  - 3,64
* - Todo
  - 210
  - 0,85
  - −0,92
  - 1,65
```

Hasta 2014 los dos productos coinciden en promedio, aunque con dispersión moderada entre sitios. Desde 2015 el DHW de CoralTemp es mucho mayor: por ejemplo, en 2023 Bahía de Banderas alcanza 19,7 °C-semanas con CoralTemp y 5,2 con OISST, e Isla Gorgona 20,8 y 11,7; el promedio de los cinco sitios pasa de 6,0 (OISST) a 13,6 (CoralTemp) ese año, y en 2026 (incompleto) de 12,8 a 17,3. Con el umbral de 8 °C-semanas, CoralTemp lo supera en 32 de los 210 sitios-año y OISST en 17; ambos coinciden en el 91 % de los casos, y en 17 de los 19 desacuerdos es CoralTemp el que lo supera. En 2015–2026 son 23 casos con CoralTemp y 11 con OISST; con 4 °C-semanas, 38 y 24 de 60. El desacuerdo se concentra, pues, en el periodo reciente.

**Qué implica.** La conclusión cualitativa se mantiene con ambos productos: el estrés térmico de 2015–2026 supera al de 1982–2014 y 2023–2026 es excepcional. Pero las cifras absolutas de la Figura 3a actualizada con OISST subestiman el estrés respecto al producto operativo de NOAA, y los umbrales de 4 y 8 °C-semanas se definieron para el DHW de CoralTemp, de modo que con OISST la actualización es conservadora. La brecha se examinó descomponiéndola en SST diaria, climatología y método ([Tabla %s](#tab-brecha)).

1. **SST diaria.** CoralTemp publica también su SST. La diferencia diaria OISST − CoralTemp en los cinco sitios tiene un sesgo medio de −0,09 a +0,25 °C y una desviación de 0,34 a 0,58 °C, y el sesgo medio cambia 0,14 °C o menos entre 2008–2014 y 2015–2026 (por ejemplo, Isla Uva +0,21 en ambos; Isla Gorgona pasa de +0,20 a +0,09). No hay una discontinuidad de SST en 2015 que explique la brecha.
2. **Climatología (MMM).** El MMM de CoralTemp, obtenido como SST − HotSpot, es constante en cada sitio y entre 0,22 y 0,46 °C menor que el calculado aquí con OISST 1985–2012: Isla del Caño 29,08 frente a 29,43 °C, Isla Uva 28,89 frente a 29,16, Isla Gorgona 27,31 frente a 27,76, Isla Darwin 27,11 frente a 27,33 y Bahía de Banderas 29,49 frente a 29,95.
3. **Método.** Es el mismo: con la SST de CoralTemp y su MMM se reproduce su DHW máximo anual (r = 1,00; error absoluto medio de 0,00 en 2009–2014 y de 0,02 en 2015–2026, con una diferencia máxima de 0,52 °C-semanas).

```{list-table} DHW máximo anual de cinco sitios con distinta SST y distinto MMM, frente a CoralTemp
:header-rows: 1
:name: tab-brecha

* - Variante
  - Periodo
  - r
  - Sesgo (variante − CoralTemp), °C-sem.
  - Error absoluto medio, °C-sem.
* - OISST + MMM propio (Figura 3a)
  - 2009–2014 (30 sitios-año)
  - 0,75
  - −0,73
  - 1,35
* - OISST + MMM propio (Figura 3a)
  - 2015–2026 (60)
  - 0,82
  - −3,13
  - 3,64
* - OISST + MMM de CoralTemp
  - 2009–2014
  - 0,73
  - +1,95
  - 2,25
* - OISST + MMM de CoralTemp
  - 2015–2026
  - 0,86
  - +1,34
  - 2,52
* - SST de CoralTemp + MMM de CoralTemp
  - 2009–2014
  - 1,00
  - 0,00
  - 0,00
* - SST de CoralTemp + MMM de CoralTemp
  - 2015–2026
  - 1,00
  - −0,02
  - 0,02
```

Aplicar el MMM de CoralTemp a la SST de OISST invierte el signo de la brecha reciente (de −3,1 a +1,3 °C-semanas) pero sobrecorrige antes de 2015 (+1,95). Es decir, la brecha no se debe a una sola causa: resulta de combinar un MMM menor y una SST diaria con otro comportamiento día a día (el umbral de 1 °C del HotSpot hace que pequeñas diferencias se amplifiquen de forma no lineal). Con los datos usados no se puede asignar la brecha a cada factor por separado ni explicar por qué los dos efectos se compensan antes de 2015 y no después; eso queda como trabajo pendiente.

## Película de la anomalía de SST

El cuaderno genera una película con una imagen por semana de la anomalía de SST (SST diaria menos la climatología mensual 1985–2012, interpolada por día) en la región 10° S–25° N y 125° O–70° O, durante 2015–2016 y desde 2023 hasta el 16 de noviembre de 2026: 308 imágenes, 38 s a 8 imágenes por segundo, 8,3 MB. La climatología se lee del grupo mensual y la SST del grupo diario del mismo repositorio en la nube. La [Figura %s](#fotograma) la reproduce; el archivo está en [`images/pto_anomalia_sst_semanal.mp4`](./images/pto_anomalia_sst_semanal.mp4) y también se reproduce dentro del cuaderno.

```{figure} #fig-pelicula
:name: fotograma

Película semanal de la anomalía de SST respecto a 1985–2012 (2015–16 y 2023–2026; 308 imágenes) y los cinco sitios de la Figura 3a. Las celdas grises son tierra. La semana del 8 de octubre de 2023 es el máximo de anomalía media regional en 2023–2024.
```

En la película (por ejemplo, en la semana del 8 de octubre de 2023), la franja ecuatorial al sur de Isla Darwin y frente a Perú supera los +3 °C, mientras que la costa del Pacífico centroamericano, donde están Isla del Caño e Isla Uva, muestra anomalías de unos +2 °C. La película se limita a describir la anomalía de SST; no atribuye causas ni evalúa mortalidad.

# Limitaciones y recomendaciones

- **Solo estrés térmico.** El cuaderno actualiza el DHW, no la cobertura coralina: el artículo no tiene datos de coral posteriores a 2014, de modo que no puede decir si las recuperaciones de 10–15 años se mantuvieron frente a los eventos de 2023–2026. Para eso se necesitan monitoreos recientes.
- **Resolución.** Un píxel de 0,25° (unos 28 km) no resuelve la variación local de arrecifes costeros pequeños, la nubosidad ni el afloramiento a escala fina.
- **Umbrales.** Los de 4 y 8 °C-semanas se definieron en sistemas estacionales y no son universales en el PTO, como ya advertía el artículo; aquí se conservan para comparar.
- **Datos recientes.** Los últimos 14 días son preliminares y 2026 no ha terminado: el DHW máximo del año puede subir.
- **Fuente intermedia.** El repositorio Icechunk lo mantiene la comunidad *ocean-icechunks*; los valores provienen de los NetCDF oficiales de NOAA, que son la fuente de respaldo.
- **Climatología fija.** Se usó 1985–2012 como en el artículo; con la tendencia de calentamiento, una climatología más reciente daría DHW menores.
- **Brecha con CoralTemp.** Desde 2015 el DHW calculado con OISST es sistemáticamente menor que el de CoralTemp (sesgo de −3,1 °C-semanas en 2015–2026). Se descartó el método y una discontinuidad de SST; el MMM de CoralTemp (0,2–0,5 °C menor) la explica solo en parte, y no se pudo asignar la brecha a cada factor. La Figura 3a actualizada debe leerse como una estimación conservadora del estrés térmico.
- **Diagnóstico con SST de 2008 en adelante.** La comparación de SST y MMM usa la SST de CoralTemp de 2008 a 2026 en los cinco sitios; antes de 2008 no se comparó la SST.
- **Contraste solo en cinco sitios.** La comparación con CoralTemp usa los píxeles de 5 km más cercanos a los cinco sitios de la Figura 3a; no se hizo para los otros 29 sitios.
- **Fuente intermedia del contraste.** CoralTemp se lee del servidor ERDDAP de PacIOOS, que redistribuye el producto de NOAA; no es el servidor oficial de NOAA.

# Agente del cuaderno

Este cuaderno también funciona como un agente: un asistente de inteligencia artificial al que se le pregunta en lenguaje natural y que responde ejecutando el código del cuaderno, no de memoria. Sigue el esquema de Paper2Agent [@miao2026], que convierte una publicación en herramientas que un modelo de lenguaje puede usar.

## Cómo funciona

El agente tiene dos partes. La primera es un servidor que ofrece los cálculos del cuaderno como herramientas mediante MCP (*Model Context Protocol*), un estándar para conectar programas con asistentes de IA. La segunda es un conjunto de instrucciones que fija qué puede responder y con qué advertencias. Ante la pregunta «¿en qué años superó Gorgona los 8 °C-semanas?», el proceso es este:

1. El modelo de lenguaje interpreta la pregunta y elige una herramienta.
2. La herramienta calcula el resultado con las funciones y los datos del cuaderno.
3. El modelo explica el resultado y añade las advertencias que correspondan; por ejemplo, que 2026 está incompleto.

El servidor toma las funciones directamente del cuaderno, sin copiarlas, de modo que ambos usan siempre el mismo método.

```{list-table} Herramientas del agente
:header-rows: 1
:name: tab-agente

* - Herramienta
  - Qué hace
  - Datos
* - `listar_sitios`
  - Muestra los 34 arrecifes y sus coordenadas
  - Repositorio
* - `dhw_maximo_anual`
  - Da el DHW máximo de cada año en un arrecife
  - Repositorio
* - `episodios_estres`
  - Cuenta las veces que se superó un umbral
  - Repositorio
* - `validar_reproduccion`
  - Compara el cálculo con los valores publicados en 2020
  - Repositorio
* - `comparar_coraltemp`
  - Contrasta OISST con CoralTemp en los cinco sitios
  - Repositorio
* - `dibujar_figura_3a`
  - Genera la Figura 3a hasta 2014 o hasta 2026
  - Repositorio
* - `dhw_en_punto`
  - Aplica el método a cualquier punto del océano
  - Nube
* - `dhw_de_serie_propia`
  - Calcula el DHW de una serie de temperatura del usuario
  - Archivo CSV local
```

## Cómo se usa

Se necesitan [Claude Code](https://claude.com/claude-code), con una cuenta activa, y [uv](https://docs.astral.sh/uv/), que instala las dependencias la primera vez.

```bash
git clone https://github.com/mromerot/cuaderno-resiliencia-arrecifes-etp
cd cuaderno-resiliencia-arrecifes-etp
claude --agent arrecifes-etp
```

La primera vez, Claude Code pide permiso para usar el servidor `arrecifes-etp`. Después se pregunta con palabras propias:

- «¿Se reproduce la Figura 3a del artículo de 2020?»
- «Compara isla Uva y Gorgona desde 2015».
- «Aplica el método a 5,5° N, 87° O entre junio y diciembre de 2023».
- «Calcula el DHW de mi sensor con el archivo sensor.csv».

Las consultas con datos del repositorio tardan segundos; las de un punto nuevo leen la nube y pueden tardar varios minutos. Las figuras y tablas que genera quedan en `agente/salidas/`. Otros asistentes compatibles con MCP pueden usar el mismo servidor con `uv run --script agente/servidor_mcp.py`; la guía completa está en [`agente/README.md`](https://github.com/mromerot/cuaderno-resiliencia-arrecifes-etp/blob/main/agente/README.md).

## Qué no hace

- **No informa sobre daño a los corales.** Calcula exposición al calor, no blanqueamiento ni mortalidad observados.
- **No pronostica ni atribuye causas.** Sus instrucciones le piden rechazar esas preguntas.
- **No consulta los datos más recientes**, salvo en `dhw_en_punto`. Las demás herramientas usan los datos guardados en el repositorio.
- **Puede equivocarse al interpretar.** Las herramientas se probaron contra los valores del artículo, pero la conversación con el modelo de lenguaje no se ha evaluado. Conviene comprobar que la respuesta cite una herramienta y revisar las cifras importantes en el cuaderno.

# Uso de inteligencia artificial

El código del cuaderno, las pruebas y el borrador de este texto se elaboraron con ayuda de un asistente de IA (Claude, de Anthropic) a partir del método del artículo original. Las cifras provienen de la ejecución del cuaderno; la verificación humana de cifras y referencias está pendiente.

# Control de calidad antes de la entrega

- El cuaderno se ejecutó completo desde una caché vacía, en un entorno Python 3.12 con las versiones de `environment.yml`.
- Las pruebas sintéticas del cálculo de DHW pasan, y la serie de SST no tiene días faltantes.
- La comparación con CoralTemp y la película se ejecutaron en el mismo entorno local; el DHW de CoralTemp salió de una caché sembrada con una descarga previa y el cuaderno solo pide los días nuevos.
- Pendiente: ejecución en un Colab limpio (incluidas las secciones nuevas), repositorio con licencia y *release*, DOI de Zenodo, revisión experta y separar el efecto del MMM y de la SST diaria en la brecha con CoralTemp.

# Instalación y compilación

Para ejecutar en la nube, abre el cuaderno en Google Colab (el enlace aparece en la portada del PDF cuando el repositorio esté publicado); la primera celda instala las dependencias. En local:

```bash
conda env create -f environment.yml
conda activate cuaderno-dhw-etp
cd notebooks && jupyter lab 01_dhw_oisst_arco.ipynb
# sitio y PDF
npm install -g mystmd
myst build --html
myst build --typst
```

# Referencias

```{bibliography}
```
