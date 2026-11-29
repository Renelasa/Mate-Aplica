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

## Contexto, metodología y resultados

### Datos y objetivo

El análisis parte del CSV normalizado de UCI. Durante la limpieza se descartaron filas y columnas vacías de exportación, se combinaron la fecha y la hora en `timestamp`, se convirtieron los `-200` en valores faltantes y se ordenaron los registros. El archivo limpio contiene 9.357 horas. Para cada ajuste se conservaron las horas con datos en las columnas requeridas, sin imputar valores. [Script de limpieza](../a.py) · [CSV limpio](../air_quality_limpio.csv)

Se eligió `CO(GT)` porque el analizador de referencia entrega la concentración horaria de monóxido de carbono en mg/m³ y el sensor `PT08.S1(CO)` está orientado nominalmente a ese gas. El objetivo es estimar el CO de la misma hora a partir de las señales disponibles en esa hora. [Ficha de UCI](https://archive.ics.uci.edu/dataset/360/air+quality)

### Ajuste y comparación cronológica

Se reprodujo la regresión por mínimos cuadrados con S1. Se omitieron 2.013 filas que carecían de CO, de S1 o de ambos. La recta ajustada en las primeras 5.875 horas válidas fue `CO estimado = −4,3119 + 0,0058 × S1`, con R² de ajuste de 0,7870. En las 1.469 horas reservadas para prueba se reprodujeron el RMSE de 0,7205 mg/m³ y el R² de 0,6930.

El modelo múltiple usó `PT08.S1(CO)`, `PT08.S3(NOx)`, `PT08.S4(NO2)`, `PT08.S5(O3)`, temperatura (`T`) y humedad relativa (`RH`). Se excluyeron las demás concentraciones `GT` porque obtenerlas requiere el analizador de referencia. También se excluyó `PT08.S2(NMHC)` porque sus lecturas en esta base son una función determinista de la concentración de benceno, según la revisión que los mantenedores del archivo TSML publicaron tras consultar a los autores del conjunto original. [Nota de TSML](https://zenodo.org/records/21871727)

Las horas completas para esos seis predictores y el CO coincidieron exactamente con las del par S1–CO. Los tres modelos compartieron las primeras 5.875 horas válidas para el ajuste (del 10/03/2004 a las 18:00 al 28/01/2005 a las 11:00) y las 1.469 posteriores para la prueba (del 28/01/2005 a las 12:00 al 04/04/2005 a las 14:00). Se usó como referencia una predicción constante de 1,9 mg/m³, la mediana del CO en el entrenamiento.

| Modelo | R² de ajuste | MAE en prueba (mg/m³) | RMSE en prueba (mg/m³) | R² en prueba |
|---|---:|---:|---:|---:|
| Mediana del entrenamiento | — | 0,9997 | 1,3013 | −0,0015 |
| Regresión con S1 | 0,7870 | 0,5499 | 0,7205 | 0,6930 |
| Regresión con S1, S3, S4, S5, T y RH | 0,8304 | 0,4650 | 0,6088 | 0,7808 |

El MAE mide cuánto se apartó en promedio la estimación del CO de referencia, en valor absoluto. El múltiple se apartó 0,4650 mg/m³ por hora, frente a 0,5499 mg/m³ con S1. El RMSE da más peso a los errores grandes y se redujo 0,1117 mg/m³ (15,5 %) al incorporar los otros predictores. El R² ligeramente negativo de la mediana indica que su error cuadrático fue mayor que el de una constante igual al promedio observado en el período de prueba.

### Residuos y gráficos

El Durbin–Watson del ajuste con S1 fue 0,329 al tratar como vecinas las filas válidas adyacentes. Para comprobar la persistencia a una hora, se calculó la correlación de Pearson entre residuos separados por exactamente 60 minutos, dentro de cada período. Los pares que cruzaban un hueco quedaron fuera. La correlación siguió siendo alta en ambas regresiones. [Definición de Durbin–Watson](https://www.statsmodels.org/stable/generated/statsmodels.stats.stattools.durbin_watson.html)

| Modelo | r a una hora en ajuste (5.706 pares) | r a una hora en prueba (1.441 pares) |
|---|---:|---:|
| Regresión con S1 | 0,8425 | 0,8199 |
| Regresión múltiple | 0,8277 | 0,7935 |

La matriz de Pearson reúne el CO de referencia y los seis predictores en las 5.875 horas de entrenamiento. Sus coeficientes son adimensionales y van de −1 a 1. Entre los predictores, S1 obtuvo el mayor valor absoluto de correlación con el CO (`r = 0,8871`, equivalente a un R² de ajuste de 0,7870 en regresión simple con intercepto). S5 fue el siguiente (`r = 0,8635`, R² de ajuste de 0,7456). Las dos rectas se estimaron con el entrenamiento. [Matriz de correlación](co-matriz-correlacion.png) · [Dispersión y recta con S1](co-s1-dispersion.png) · [Dispersión y recta con S5](co-mejor-predictor-adicional.png)

El gráfico de prueba compara el CO estimado con el observado y muestra los residuos frente a los valores estimados. Un residuo positivo indica que el modelo subestimó la concentración. El ajuste lineal produjo algunas estimaciones negativas en prueba, cinco con S1 y once con el múltiple. Se conservaron al calcular las métricas. La serie temporal muestra los dos modelos y el CO de referencia durante los primeros siete días completos de prueba, del 29/01/2005 a las 00:00 al 04/02/2005 a las 23:00. Las líneas se interrumpen en las cinco horas sin datos válidos. [Estimaciones y residuos en prueba](co-regresion-errores.png) · [Serie horaria de prueba](co-semana-prueba.png)

### Regresión exploratoria con todos los predictores

Al exigir datos en todas las columnas quedaron 827 horas, concentradas entre el 10/03/2004 y el 01/05/2004, en gran parte por los faltantes de `NMHC(GT)`. Se usaron 661 para el ajuste, que obtuvo un R² de 0,9769, y se reservaron 166. El resultado es exploratorio porque el ajuste cubre un período mucho más corto e incluye concentraciones de referencia y el canal S2.

Los valores p del ajuste múltiple describen la asociación de cada variable con el CO condicionada a los demás predictores y a ese conjunto de horas. Por ejemplo, el valor p de S3 fue 0,200 en el múltiple, mientras que en su ajuste simple fue muy pequeño y se calculó sobre otra muestra. Los predictores correlacionados comparten información y la autocorrelación de los residuos (r de 0,6352 entre 623 pares consecutivos en este ajuste) compromete los errores estándar convencionales. La disponibilidad de las variables en la misma hora y el desempeño en prueba sustentan la comparación principal. [Covarianzas y errores estándar de OLS en statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.RegressionResults.get_robustcov_results.html)

Para reproducir los resultados, instala `pandas`, `scipy`, `statsmodels` y `matplotlib`, y ejecuta `python regresion_lineal.py`. El script lee el CSV limpio, imprime las métricas y guarda los gráficos en `docs/`. [Script de regresión](../regresion_lineal.py)

### Diagnóstico de multicolinealidad de S1 y S5

Se ajustaron tres regresiones por mínimos cuadrados con intercepto para estimar `CO(GT)` en la muestra común. La especificación completa incluye S1, S3, S4, S5, T y RH. Las otras dos retiran S1 o S5, respectivamente. Se dividieron cronológicamente las 5.875 horas válidas del entrenamiento original en un 80 % de ajuste y un 20 % de validación. Los tres modelos usaron las mismas horas en cada tramo. Las 1.469 horas posteriores quedaron reservadas para la evaluación final de esta comparación. [CSV limpio](../air_quality_limpio.csv)

| Tramo | Horas válidas | Primera hora | Última hora |
|---|---:|---|---|
| Ajuste | 4.700 | 10/03/2004 18:00 | 27/11/2004 23:00 |
| Validación | 1.175 | 28/11/2004 00:00 | 28/01/2005 11:00 |
| Prueba final reservada | 1.469 | 28/01/2005 12:00 | 04/04/2005 14:00 |

Los VIF se calcularon en las 4.700 horas de ajuste. Las regresiones auxiliares incluyen intercepto. La tabla muestra solo los predictores. Los valores 5 y 10 sirven como referencias orientativas.

| Predictor | Completa | Sin S1 | Sin S5 |
|---|---:|---:|---:|
| S1 | 6,98 | — | 5,25 |
| S3 | 4,54 | 4,51 | 3,06 |
| S4 | 4,69 | 3,34 | 4,59 |
| S5 | 7,51 | 5,65 | — |
| T | 4,22 | 3,83 | 3,68 |
| RH | 2,69 | 2,59 | 2,54 |

Al retirar S5, el VIF de S1 bajó de 6,98 a 5,25. Al retirar S1, el de S5 bajó de 7,51 a 5,65. Ambos VIF siguen por encima de 5 en sus respectivas especificaciones reducidas. El VIF máximo del modelo completo fue 7,51.

El cambio de RMSE se mide respecto al modelo completo en las mismas 1.175 horas de validación.

| Modelo | MAE (mg/m³) | RMSE (mg/m³) | R² | Cambio de RMSE (mg/m³) |
|---|---:|---:|---:|---:|
| Completa | 0,5519 | 0,7963 | 0,7393 | 0,0000 |
| Sin S1 | 0,5917 | 0,8333 | 0,7145 | +0,0370 |
| Sin S5 | 0,5844 | 0,8471 | 0,7050 | +0,0508 |

En el modelo completo se contrastó por separado si el coeficiente de S1 y el de S5 eran iguales a cero, condicionando por los demás predictores. Los contrastes son bilaterales y usan una distribución t de Student de referencia con 4.693 grados de libertad. La covarianza clásica se presenta como referencia. La covarianza HAC de Newey–West usa pesos de Bartlett hasta 24 horas para cubrir el rezago de un día y una corrección por tamaño muestral de 4.700/4.693. En cada rezago se usan únicamente los pares de observaciones separados por exactamente ese número de horas. Los huecos se conservan al medir la distancia entre observaciones. [Newey y West](https://www.nber.org/papers/t0055) · [Datta y Du, HAC con datos faltantes](https://www.federalreserve.gov/econres/ifdp/nonparametric-hac-estimation-for-time-series-data-with-missing-observations.htm)

| Covarianza | Sensor | Coeficiente | Error estándar | t | Valor p | IC del 95 % (inferior a superior) |
|---|---|---:|---:|---:|---:|---:|
| Clásica | S1 | 0,00287501 | 0,00009560 | 30,0719 | 7,681 × 10⁻¹⁸² | 0,00268758 a 0,00306244 |
| Clásica | S5 | 0,00072509 | 0,00005750 | 12,6108 | 6,994 × 10⁻³⁶ | 0,00061237 a 0,00083782 |
| HAC (24 h) | S1 | 0,00287501 | 0,00027142 | 10,5925 | 6,320 × 10⁻²⁶ | 0,00234290 a 0,00340712 |
| HAC (24 h) | S5 | 0,00072509 | 0,00016529 | 4,3869 | 1,175 × 10⁻⁵ | 0,00040106 a 0,00104913 |

Con HAC aumentaron los errores estándar y ambos intervalos del 95 % quedaron por encima de cero.

Ejecuta `python regresion_lineal.py --diagnostico-sensores` para reproducir este diagnóstico. [Código](../regresion_lineal.py)

### Índice combinado S1–S5

El diagnóstico previo motivó esta comparación. Los VIF de S1 y S5 fueron 6,98 y 7,51 cuando ambos sensores entraron en la regresión. Al retirar el otro sensor, bajaron a 5,25 para S1 y 5,65 para S5.

Se compararon dos regresiones para estimar la concentración horaria de monóxido de carbono en mg/m³. Ambas incluyeron S3, S4, temperatura y humedad relativa. La regresión de referencia incluyó S1 y S5 como predictores separados. La otra los reemplazó por el promedio de sus dos puntuaciones estandarizadas.

`I = (z_S1 + z_S5) / 2`, con `z_S = (S − media_ajuste(S)) / DE_ajuste(S)`.

La media y la desviación estándar muestral de cada sensor se calcularon en las horas de ajuste de cada etapa y se aplicaron a las horas posteriores. Para la validación se usaron las primeras 4.700 horas válidas de ajuste y las 1.175 siguientes para evaluar. Para la prueba final se reajustaron los dos modelos y se recalculó la estandarización con las 5.875 horas del entrenamiento original. Los modelos se evaluaron en las mismas 1.469 horas posteriores.

Los cambios de RMSE se calcularon con los valores sin redondear y se expresaron respecto al modelo con los sensores separados.

#### Validación cronológica (1.175 horas)

| Modelo | MAE (mg/m³) | RMSE (mg/m³) | R² | Δ RMSE (mg/m³) | Δ RMSE (%) |
|---|---:|---:|---:|---:|---:|
| S1 y S5 separados | 0,5519 | 0,7963 | 0,7393 | 0,0000 | 0,00 |
| Índice S1–S5 | 0,5470 | 0,7835 | 0,7476 | −0,0128 | −1,61 |

#### Prueba final (1.469 horas)

| Modelo | MAE (mg/m³) | RMSE (mg/m³) | R² | Δ RMSE (mg/m³) | Δ RMSE (%) |
|---|---:|---:|---:|---:|---:|
| S1 y S5 separados | 0,4650 | 0,6088 | 0,7808 | 0,0000 | 0,00 |
| Índice S1–S5 | 0,4704 | 0,6096 | 0,7802 | +0,0008 | +0,13 |

#### Diagnóstico gráfico de los residuos

El gráfico Q–Q compara los residuos de las mismas 1.469 horas de prueba final con los cuantiles de una distribución normal. Cada residuo es la diferencia entre el CO observado y el estimado. La línea discontinua es la referencia normal ajustada a los puntos de cada panel.

![Gráfico Q–Q normal de residuos para los modelos con S1 y S5 separados y con el índice combinado](co-qq-residuos-indice.png)

En ambos modelos, los puntos centrales siguen aproximadamente la recta. En la cola derecha, los residuos extremos quedan por encima de ella. Esto indica que las subestimaciones más grandes superan lo que sugiere la referencia normal. Los residuos positivos máximos fueron 2,30 mg/m³ con los sensores separados y 2,40 mg/m³ con el índice.

Ejecuta `python regresion_lineal.py --indice-sensores` para reproducir las dos comparaciones y generar el gráfico. [Código](../regresion_lineal.py) · [CSV limpio](../air_quality_limpio.csv)

### Box–Cox del CO con el índice S1–S5

Se ajustaron dos regresiones con intercepto y los mismos predictores (índice S1–S5, S3, S4, temperatura y humedad relativa). Se usaron las primeras 4.700 horas válidas para el ajuste y las 1.175 siguientes para la validación, del 28/11/2004 a las 00:00 al 28/01/2005 a las 11:00. El índice se construyó con las medias y desviaciones estándar de las 4.700 horas de ajuste. Las 1.469 horas de prueba final quedaron reservadas para esta comparación.

El segundo modelo transformó los valores positivos de CO con Box–Cox. Para cada potencia candidata se reajustó la regresión y se calculó la log-verosimilitud perfilada con la suma de cuadrados residual y el jacobiano de la transformación. Maximizar ese perfil con las horas de ajuste dio una potencia estimada de 0,444722. [Box y Cox (1964), sección 3](https://nd.psychstat.org/_media/lab/papers/box_cox_1964.pdf)

$z = (y^\lambda - 1) / \lambda$ si $\lambda \ne 0$ y $z = \log(y)$ si $\lambda = 0$.

Para calcular MAE y RMSE en mg/m³ se aplicó la inversa de Box–Cox directamente a cada predicción transformada. Las 1.175 predicciones estuvieron dentro del dominio de la inversa. Para $\lambda \ne 0$, la inversa es $\hat y = (1 + \lambda \hat z)^{1/\lambda}$. Si $\lambda = 0$, es $\hat y = \exp(\hat z)$. [Inversa de Box–Cox en SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.inv_boxcox.html)

| Modelo | MAE en validación (mg/m³) | RMSE en validación (mg/m³) |
|---|---:|---:|
| Índice S1–S5 | 0,5470 | 0,7835 |
| Índice S1–S5 con Box–Cox | 0,5334 | 0,7832 |

Los dos gráficos usan residuos de validación, calculados como observado menos ajustado en la escala de cada modelo. Para comparar la dispersión, se ordenaron las horas por el valor ajustado de cada modelo y se calculó la desviación estándar muestral de sus residuos en cinco grupos de 235 horas.

| Quintil del valor ajustado | DE del residuo original (mg/m³) | DE del residuo transformado (escala Box–Cox) |
|---|---:|---:|
| 1 (más bajo) | 0,5051 | 0,5896 |
| 2 | 0,5049 | 0,5167 |
| 3 | 0,5843 | 0,4721 |
| 4 | 0,7578 | 0,5228 |
| 5 (más alto) | 1,1933 | 0,5245 |
| Razón entre la mayor y la menor DE | 2,3635 | 1,2491 |

![Residuos frente a valores ajustados en validación para el índice original y con Box–Cox](co-box-cox-residuos-validacion.png)

![Q–Q normal de los residuos de validación en la escala de cada modelo](co-box-cox-qq-validacion.png)

La dispersión se volvió más uniforme en la escala Box–Cox. En la escala original, el quintil de mayores valores ajustados concentró la mayor dispersión. La razón entre la mayor y la menor desviación estándar bajó de 2,36 a 1,25 con la transformación. El Q–Q aún muestra separaciones de la recta en ambas colas. Al volver a mg/m³, el MAE bajó de 0,5470 a 0,5334 y el RMSE pasó de 0,7835 a 0,7832.

Ejecuta `python regresion_lineal.py --box-cox-indice` para reproducir la comparación y generar las dos figuras. [Código](../regresion_lineal.py)

### Texto para el póster

Estimamos la concentración horaria de monóxido de carbono a partir de las señales de sensores y las condiciones meteorológicas de la misma hora. En 1.469 horas de prueba posteriores al entrenamiento, incorporar S3, S4, S5, temperatura y humedad relativa a S1 redujo el RMSE de 0,72 a 0,61 mg/m³ y aumentó el R² de 0,69 a 0,78. Los residuos del modelo múltiple conservaron una correlación de 0,79 entre horas consecutivas.

Al combinar S1 y S5 en un solo índice, el RMSE bajó un 1,61 % en validación y subió un 0,13 % en la prueba final. Con un coeficiente menos, el índice obtuvo un error muy parecido al de la regresión con ambos sensores separados en las 1.469 horas de prueba.

## Fuente

Vito, S. (2008). *Air Quality* [conjunto de datos]. UCI Machine Learning Repository. [DOI 10.24432/C59K5F](https://doi.org/10.24432/C59K5F). [Ficha de UCI](https://archive.ics.uci.edu/dataset/360/air+quality) · [Diccionario de variables](https://archive.ics.uci.edu/api/dataset?id=360) · [CSV normalizado](https://archive.ics.uci.edu/static/public/360/data.csv).
