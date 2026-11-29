# Datos del póster de calidad del aire

**Relación entre sensores ambientales y contaminación atmosférica**

René Aspée y Vicente Daneri

El póster en Beamer estudiará la relación entre las señales horarias de cinco sensores químicos, las condiciones meteorológicas y las concentraciones medidas por un analizador de referencia. La sensibilidad cruzada y la deriva de los sensores son relevantes al interpretar esas relaciones.

## Comparación de los archivos originales

| Archivo | Formato y precisión |
|---|---|
| [AirQualityUCI.csv](../datos/AirQualityUCI.csv) | Punto y coma como separador, coma decimal, fecha `DD/MM/YYYY` y hora `HH.MM.SS`. Los valores están redondeados. |
| [AirQualityUCI.xlsx](../datos/AirQualityUCI.xlsx) | Fechas y horas almacenadas como celdas de Excel. Los valores numéricos conservan más decimales que los que se muestran en pantalla. |

Ambos archivos contienen 9.357 observaciones horarias y 15 variables. Las marcas de tiempo coinciden fila por fila, desde el 10 de marzo de 2004 a las 18:00 hasta el 4 de abril de 2005 a las 14:00, sin saltos horarios ni duplicados. Cada archivo incluye dos columnas vacías y 114 filas vacías al final.

Todos los valores numéricos coinciden al redondear el XLSX a la precisión del CSV. Por ejemplo, la primera lectura de `PT08.S2(NMHC)` es 1045,5 en el XLSX y 1046 en el CSV. El XLSX permite conservar la precisión disponible si el análisis la requiere.

La ficha de UCI indica 9.358 observaciones y describe una cobertura de marzo de 2004 a febrero de 2005. Las cifras y fechas anteriores corresponden a los registros comprobados en los archivos del repositorio.

## Diccionario de variables

`GT` identifica las concentraciones medias horarias del analizador de referencia. `PT08` identifica las respuestas medias horarias de los sensores químicos. El compuesto entre paréntesis indica la orientación nominal de cada sensor.

| Variable | Significado | Unidad indicada por UCI | Faltantes |
|---|---|---|---:|
| `Date` | Fecha de la observación | — | 0 |
| `Time` | Hora de la observación | — | 0 |
| `CO(GT)` | Concentración de monóxido de carbono | mg/m³ | 1.683 |
| `PT08.S1(CO)` | Sensor de óxido de estaño, orientado a CO | Sin especificar | 366 |
| `NMHC(GT)` | Concentración total de hidrocarburos no metánicos | µg/m³ | 8.443 |
| `C6H6(GT)` | Concentración de benceno | µg/m³ | 366 |
| `PT08.S2(NMHC)` | Sensor de óxido de titanio, orientado a hidrocarburos no metánicos | Sin especificar | 366 |
| `NOx(GT)` | Concentración total de óxidos de nitrógeno | ppb | 1.639 |
| `PT08.S3(NOx)` | Sensor de óxido de tungsteno, orientado a NOₓ | Sin especificar | 366 |
| `NO2(GT)` | Concentración de dióxido de nitrógeno | µg/m³ | 1.642 |
| `PT08.S4(NO2)` | Sensor de óxido de tungsteno, orientado a NO₂ | Sin especificar | 366 |
| `PT08.S5(O3)` | Sensor de óxido de indio, orientado al ozono | Sin especificar | 366 |
| `T` | Temperatura del aire | °C | 366 |
| `RH` | Humedad relativa | % | 366 |
| `AH` | Humedad absoluta | Sin especificar | 366 |

La base incluye la respuesta del sensor orientado al ozono y carece de una concentración de ozono medida por el analizador de referencia.

## Importación y depuración en Python

La [captura de UCI](importacion-uci.png) muestra `fetch_ucirepo(id=360)`. El paquete descarga el CSV normalizado, cuyos valores numéricos coinciden con los del CSV original. UCI registra las 15 columnas como `Feature`, de modo que `air_quality.data.targets` devuelve `None`. La variable objetivo se selecciona para cada análisis, por ejemplo, `C6H6(GT)` para estimar benceno.

El proyecto ya incluye [a.py](../a.py), que descarga el CSV normalizado de UCI y genera [air_quality_limpio.csv](../air_quality_limpio.csv) al ejecutar `python a.py` con pandas instalado. El script combina fecha y hora en `timestamp` y convierte `-200` en un valor faltante.

Los `-200` ocupan las mismas celdas en ambos originales. Exigir datos completos en las 15 variables dejaría solo 827 horas. Para cada análisis interesa conservar las horas que tienen datos en las columnas que se usan. `NMHC(GT)` concentra la mayor proporción de faltantes, con 8.443 horas (90,2 %).

## Fuente

Vito, S. (2008). *Air Quality* [conjunto de datos]. UCI Machine Learning Repository. [DOI 10.24432/C59K5F](https://doi.org/10.24432/C59K5F). [Ficha de UCI](https://archive.ics.uci.edu/dataset/360/air+quality) · [Diccionario de variables](https://archive.ics.uci.edu/api/dataset?id=360) · [CSV normalizado](https://archive.ics.uci.edu/static/public/360/data.csv).
