"""Regresiones lineales de CO. Requiere numpy, pandas, scipy, statsmodels y matplotlib."""

from argparse import ArgumentParser
from math import floor, isfinite, log, sqrt
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from matplotlib import dates as mdates
from matplotlib.figure import Figure
from scipy.optimize import minimize_scalar
from scipy.special import betaln, boxcox, hyp2f1, inv_boxcox
from scipy.stats import probplot
from statsmodels.regression.linear_model import RegressionResultsWrapper
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson


CSV = Path(__file__).with_name("air_quality_limpio.csv")
GRAFICOS = CSV.parent / "docs"
PREDICTOR = "PT08.S1(CO)"
PREDICTOR_S5 = "PT08.S5(O3)"
TARGET = "CO(GT)"
PREDICTORES_MULTIPLES = [PREDICTOR, "PT08.S3(NOx)", "PT08.S4(NO2)", PREDICTOR_S5, "T", "RH"]
INDICE_SENSORES = "Índice S1–S5"
COLOR_S1 = "#a64c29"
COLOR_MULTIPLE = "#176d86"
COLOR_REFERENCIA = "#1e2530"


def dividir_muestra(
    datos: pd.DataFrame, predictores: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    filas_validas = datos[[TARGET, *predictores]].dropna()
    corte = int(0.8 * len(filas_validas))
    return filas_validas.iloc[:corte], filas_validas.iloc[corte:]


def ajustar_ols(ajuste: pd.DataFrame, predictores: list[str]) -> RegressionResultsWrapper:
    x_ajuste = sm.add_constant(ajuste[predictores], has_constant="add")
    return sm.OLS(ajuste[TARGET], x_ajuste).fit()


def ajustar_modelo(
    datos: pd.DataFrame, predictores: list[str]
) -> tuple[RegressionResultsWrapper, pd.DataFrame]:
    ajuste, prueba = dividir_muestra(datos, predictores)
    return ajustar_ols(ajuste, predictores), prueba


def formatear_valor_p(modelo: RegressionResultsWrapper, termino: str) -> str:
    valor_p = modelo.pvalues[termino]
    estadistico_t = modelo.tvalues[termino]
    if valor_p != 0 or not isfinite(estadistico_t):
        return f"{valor_p:.3e}"

    # La beta incompleta en escala logarítmica permite mostrar valores p muy pequeños.
    grados_libertad = modelo.df_resid
    a = grados_libertad / 2
    z = grados_libertad / (grados_libertad + estadistico_t**2)
    log_p = a * log(z) + log(hyp2f1(a, 0.5, a + 1, z)) - log(a) - betaln(a, 0.5)
    log10_p = log_p / log(10)
    exponente = floor(log10_p)
    mantisa = 10 ** (log10_p - exponente)
    return f"{mantisa:.3f}e{exponente}"


def predecir(
    modelo: RegressionResultsWrapper, datos: pd.DataFrame, predictores: list[str]
) -> pd.Series:
    return modelo.predict(sm.add_constant(datos[predictores], has_constant="add"))


def calcular_metricas(observado: pd.Series, estimado: pd.Series) -> dict[str, float]:
    error = observado - estimado
    mse = error.pow(2).mean()
    return {
        "MAE (mg/m³)": error.abs().mean(),
        "RMSE (mg/m³)": sqrt(mse),
        "R²": 1 - mse / observado.var(ddof=0),
    }


def mostrar_periodos(ajuste: pd.DataFrame, prueba: pd.DataFrame) -> None:
    for nombre, muestra in [("Ajuste", ajuste), ("Prueba", prueba)]:
        print(f"{nombre}: {len(muestra)} horas, de {muestra.index.min()} a {muestra.index.max()}")


def diagnosticar_residuos(nombre: str, residuos: pd.Series) -> None:
    consecutivas = residuos.index.to_series().diff().eq(pd.Timedelta(hours=1))
    anteriores = residuos.shift().loc[consecutivas]
    actuales = residuos.loc[consecutivas]
    correlacion = actuales.corr(anteriores)
    print(
        f"{nombre}: DW por filas = {durbin_watson(residuos):.3f}, "
        f"r a 1 hora = {correlacion:.4f} ({len(actuales)} pares)"
    )


def graficar_dispersion(
    ajuste: pd.DataFrame,
    prueba: pd.DataFrame,
    modelo: RegressionResultsWrapper,
    predictor: str,
    archivo: str,
) -> None:
    figura = Figure(figsize=(7.8, 4.8), layout="constrained")
    eje = figura.subplots()
    eje.scatter(
        ajuste[predictor], ajuste[TARGET], s=9, alpha=0.24,
        color=COLOR_MULTIPLE, linewidths=0, label="Entrenamiento",
    )
    eje.scatter(
        prueba[predictor], prueba[TARGET], s=9, alpha=0.36,
        color=COLOR_S1, linewidths=0, label="Prueba",
    )
    valores = ajuste[predictor]
    extremos = pd.DataFrame({predictor: [valores.min(), valores.max()]})
    eje.plot(
        extremos[predictor], predecir(modelo, extremos, [predictor]),
        color=COLOR_REFERENCIA, linewidth=2, label="Recta ajustada",
    )
    etiquetas = {"T": "Temperatura (°C)", "RH": "Humedad relativa (%)"}
    eje.set(xlabel=etiquetas.get(predictor, predictor), ylabel="CO de referencia (mg/m³)")
    eje.set_axisbelow(True)
    eje.grid(alpha=0.2)
    eje.legend(loc="upper left", frameon=False, markerscale=1.8)
    figura.savefig(GRAFICOS / archivo, dpi=220)


def graficar_ajuste_y_errores(estimaciones: pd.DataFrame) -> None:
    figura = Figure(figsize=(10, 4.8), layout="constrained")
    eje_ajuste, eje_error = figura.subplots(1, 2)
    observado = estimaciones[TARGET]
    minimo = estimaciones.min().min()
    maximo = estimaciones.max().max()
    margen = 0.03 * (maximo - minimo)
    limites = (minimo - margen, maximo + margen)
    eje_ajuste.plot(limites, limites, color=COLOR_REFERENCIA, linewidth=1, linestyle="--")
    eje_error.axhline(0, color=COLOR_REFERENCIA, linewidth=1, linestyle="--")
    for nombre, color in [("S1", COLOR_S1), ("Múltiple", COLOR_MULTIPLE)]:
        estimado = estimaciones[nombre]
        eje_ajuste.scatter(
            observado, estimado, s=9, alpha=0.26, linewidths=0, color=color, label=nombre,
        )
        eje_error.scatter(estimado, observado - estimado, s=9, alpha=0.26, linewidths=0, color=color)
    eje_ajuste.set(
        title="Estimaciones en prueba", xlabel="CO observado (mg/m³)",
        ylabel="CO estimado (mg/m³)", xlim=limites, ylim=limites,
    )
    eje_ajuste.set_aspect("equal", adjustable="box")
    eje_error.set(
        title="Residuos en prueba", xlabel="CO estimado (mg/m³)",
        ylabel="CO observado − estimado (mg/m³)",
    )
    for eje in (eje_ajuste, eje_error):
        eje.set_axisbelow(True)
        eje.grid(alpha=0.2)
    eje_ajuste.legend(loc="upper left", frameon=False, markerscale=1.8)
    figura.savefig(GRAFICOS / "co-regresion-errores.png", dpi=220)


def graficar_correlaciones(ajuste: pd.DataFrame, prueba: pd.DataFrame) -> None:
    correlaciones = ajuste[[TARGET, *PREDICTORES_MULTIPLES]].corr(method="pearson")
    magnitudes = correlaciones[TARGET].drop(TARGET).abs()
    mejor = magnitudes.idxmax()
    adicional = magnitudes.drop(PREDICTOR).idxmax()
    print("\nRegresiones de un solo predictor en la muestra común")
    for etiqueta, predictor in [("Mayor asociación con CO", mejor), ("Mayor asociación aparte de S1", adicional)]:
        r = correlaciones.loc[predictor, TARGET]
        print(f"{etiqueta}: {predictor}, r = {r:.4f}, R² de ajuste = {r**2:.4f}")

    modelo_adicional = ajustar_ols(ajuste, [adicional])
    graficar_dispersion(ajuste, prueba, modelo_adicional, adicional, "co-mejor-predictor-adicional.png")

    figura = Figure(figsize=(6.5, 5.5), layout="constrained")
    eje = figura.subplots()
    imagen = eje.imshow(correlaciones.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    etiquetas = ["CO(GT)", "S1", "S3", "S4", "S5", "T", "RH"]
    eje.set_xticks(range(len(etiquetas)), etiquetas)
    eje.set_yticks(range(len(etiquetas)), etiquetas)
    for fila, valores in enumerate(correlaciones.to_numpy()):
        for columna, valor in enumerate(valores):
            color = "white" if abs(valor) >= 0.65 else COLOR_REFERENCIA
            eje.text(columna, fila, f"{valor:.2f}".replace(".", ","), ha="center", va="center", color=color)
    figura.colorbar(imagen, ax=eje, shrink=0.85, label="r de Pearson")
    eje.set_title("Correlaciones en las horas de entrenamiento", pad=12)
    figura.savefig(GRAFICOS / "co-matriz-correlacion.png", dpi=220)


def graficar_semana(estimaciones: pd.DataFrame) -> None:
    inicio = estimaciones.index.min().ceil("D")
    horas = pd.date_range(inicio, periods=7 * 24, freq="h")
    semana = estimaciones.reindex(horas)
    figura = Figure(figsize=(10, 4.5), layout="constrained")
    eje = figura.subplots()
    eje.plot(semana.index, semana[TARGET], color=COLOR_REFERENCIA, linewidth=1.7, label="Observado")
    eje.plot(
        semana.index, semana["S1"], color=COLOR_S1, linewidth=1.3,
        linestyle="--", label="Estimado con S1",
    )
    eje.plot(
        semana.index, semana["Múltiple"], color=COLOR_MULTIPLE, linewidth=1.3,
        linestyle="-.", label="Estimado con regresión múltiple",
    )
    eje.set(xlabel="Fecha (día/mes)", ylabel="CO (mg/m³)", xlim=(horas[0], horas[-1]))
    eje.xaxis.set_major_locator(mdates.DayLocator())
    eje.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    eje.set_axisbelow(True)
    eje.grid(alpha=0.2)
    eje.legend(loc="upper left", ncols=3, frameon=False, bbox_to_anchor=(0, 1.13))
    figura.savefig(GRAFICOS / "co-semana-prueba.png", dpi=220)
    print(f"Semana graficada: {horas[0]} a {horas[-1]}, {semana[TARGET].count()} de {len(horas)} horas válidas")


def comparar_modelos(
    datos: pd.DataFrame, ajuste_s1: pd.DataFrame, prueba_s1: pd.DataFrame
) -> None:
    ajuste, prueba = dividir_muestra(datos, PREDICTORES_MULTIPLES)
    print("\nComparación en la muestra común")
    mostrar_periodos(ajuste, prueba)
    print(f"Filas omitidas: {len(datos) - len(ajuste) - len(prueba)}")
    if ajuste.index.equals(ajuste_s1.index) and prueba.index.equals(prueba_s1.index):
        print("Las horas de ajuste y prueba coinciden con las de la regresión original.")

    modelos = {"S1": [PREDICTOR], "Múltiple": PREDICTORES_MULTIPLES}
    estimaciones = prueba[[TARGET]].copy()
    residuos_ajuste = {}
    mediana = ajuste[TARGET].median()
    estimaciones["Mediana de ajuste"] = mediana
    print(f"Mediana de ajuste: {mediana:.4f} mg/m³")
    for nombre, predictores in modelos.items():
        modelo = ajustar_ols(ajuste, predictores)
        residuos_ajuste[nombre] = modelo.resid
        estimaciones[nombre] = predecir(modelo, prueba, predictores)
        print(f"R² de ajuste ({nombre}): {modelo.rsquared:.4f}")

    resultados = {
        nombre: calcular_metricas(prueba[TARGET], estimaciones[nombre])
        for nombre in ["Mediana de ajuste", *modelos]
    }
    print("\nMétricas en prueba")
    print(pd.DataFrame.from_dict(resultados, orient="index").to_string(float_format="%.4f"))
    print("\nPersistencia de los residuos")
    for nombre in modelos:
        diagnosticar_residuos(f"{nombre}, ajuste", residuos_ajuste[nombre])
        diagnosticar_residuos(f"{nombre}, prueba", prueba[TARGET] - estimaciones[nombre])
    graficar_semana(estimaciones)
    graficar_ajuste_y_errores(estimaciones[[TARGET, *modelos]])
    graficar_correlaciones(ajuste, prueba)


def explorar_todos_los_predictores(
    datos: pd.DataFrame, modelo_s1: RegressionResultsWrapper
) -> None:
    predictores = datos.columns.drop(TARGET).to_list()
    modelos_simples = {PREDICTOR: modelo_s1}
    modelos_simples.update({
        predictor: ajustar_modelo(datos, [predictor])[0]
        for predictor in predictores if predictor != PREDICTOR
    })
    ajuste_multiple, prueba_multiple = dividir_muestra(datos, predictores)
    modelo_multiple = ajustar_ols(ajuste_multiple, predictores)

    filas_ajuste = int(modelo_multiple.nobs)
    filas_completas = filas_ajuste + len(prueba_multiple)
    print(f"\nAnálisis exploratorio con todos los predictores de {TARGET}")
    print(f"Regresión múltiple: {filas_ajuste} de {filas_completas} filas completas para el ajuste")
    mostrar_periodos(ajuste_multiple, prueba_multiple)
    print(f"R² de ajuste: {modelo_multiple.rsquared:.4f}")
    diagnosticar_residuos("Exploratorio, ajuste", modelo_multiple.resid)
    print("Regresiones simples: primer 80 % de las filas válidas de cada par")
    tabla = pd.DataFrame(
        {
            "p (regresión múltiple)": [
                formatear_valor_p(modelo_multiple, termino)
                for termino in [*predictores, "const"]
            ],
            "p (regresión simple)": [
                formatear_valor_p(modelos_simples[predictor], predictor)
                for predictor in predictores
            ] + ["—"],
        },
        index=[*predictores, "Intercepto"],
    )
    print(tabla.rename_axis("Variable").to_string())


def covarianza_hac_horaria(
    modelo: RegressionResultsWrapper, max_rezago: int
) -> np.ndarray:
    """Covarianza Newey–West con pesos Bartlett según horas transcurridas."""
    fechas = modelo.resid.index
    puntajes = modelo.model.exog * modelo.resid.to_numpy()[:, None]
    suma_productos = puntajes.T @ puntajes
    for rezago in range(1, max_rezago + 1):
        anteriores = fechas.get_indexer(fechas - pd.Timedelta(hours=rezago))
        hay_par = anteriores >= 0
        productos = puntajes[hay_par].T @ puntajes[anteriores[hay_par]]
        peso = 1 - rezago / (max_rezago + 1)
        suma_productos += peso * (productos + productos.T)

    inversa_xtx = modelo.normalized_cov_params.to_numpy()
    correccion = modelo.nobs / modelo.df_resid
    return correccion * (inversa_xtx @ suma_productos @ inversa_xtx)


def diagnosticar_multicolinealidad(datos: pd.DataFrame) -> None:
    entrenamiento, prueba_final = dividir_muestra(datos, PREDICTORES_MULTIPLES)
    ajuste, validacion = dividir_muestra(entrenamiento, PREDICTORES_MULTIPLES)
    print(f"Diagnóstico de S1 y S5 para {TARGET}")
    print(f"Entrenamiento original: {len(entrenamiento)} horas válidas")
    for nombre, muestra in [
        ("Ajuste", ajuste), ("Validación", validacion), ("Prueba final reservada", prueba_final),
    ]:
        print(f"{nombre}: {len(muestra)} horas válidas, de {muestra.index[0]} a {muestra.index[-1]}")

    etiquetas = dict(zip(PREDICTORES_MULTIPLES, ["S1", "S3", "S4", "S5", "T", "RH"]))
    especificaciones = {
        "Completa": PREDICTORES_MULTIPLES,
        "Sin S1": [columna for columna in PREDICTORES_MULTIPLES if columna != PREDICTOR],
        "Sin S5": [columna for columna in PREDICTORES_MULTIPLES if columna != PREDICTOR_S5],
    }
    modelos = {}
    vif = {}
    metricas = {}
    for nombre, predictores in especificaciones.items():
        modelo = ajustar_ols(ajuste, predictores)
        modelos[nombre] = modelo
        vif[nombre] = {
            etiquetas[columna]: variance_inflation_factor(modelo.model.exog, i)
            for i, columna in enumerate(modelo.model.exog_names) if columna != "const"
        }
        estimado = predecir(modelo, validacion, predictores)
        metricas[nombre] = calcular_metricas(validacion[TARGET], estimado)

    print("\nVIF en ajuste (referencias orientativas: 5 y 10)")
    tabla_vif = pd.DataFrame(vif).reindex(etiquetas.values()).rename_axis("Predictor")
    print(tabla_vif.to_string(float_format="%.2f", na_rep="—"))
    for sensor, especificacion in [("S1", "Sin S5"), ("S5", "Sin S1")]:
        inicial = tabla_vif.loc[sensor, "Completa"]
        reducido = tabla_vif.loc[sensor, especificacion]
        print(f"{sensor} ({especificacion}): {inicial:.2f} → {reducido:.2f} ({reducido - inicial:+.2f})")

    print("\nMétricas de validación cronológica")
    tabla_metricas = pd.DataFrame.from_dict(metricas, orient="index").rename_axis("Modelo")
    rmse = tabla_metricas["RMSE (mg/m³)"]
    delta = "Δ RMSE (mg/m³)"
    tabla_metricas[delta] = rmse - rmse.loc["Completa"]
    print(tabla_metricas.to_string(float_format="%.4f", formatters={delta: "{:+.4f}".format}))

    completo = modelos["Completa"]
    sensores = [PREDICTOR, PREDICTOR_S5]
    restricciones = np.eye(len(completo.params))[completo.params.index.get_indexer(sensores)]
    max_rezago = 24
    covarianzas = {
        "Clásica": completo.cov_params(),
        f"HAC ({max_rezago} h)": covarianza_hac_horaria(completo, max_rezago),
    }
    contrastes = {
        nombre: completo.t_test(restricciones, cov_p=covarianza, use_t=True).summary_frame(
            xname=[etiquetas[sensor] for sensor in sensores], alpha=0.05
        )
        for nombre, covarianza in covarianzas.items()
    }
    tabla_contrastes = pd.concat(contrastes, names=["Covarianza", "Sensor"])
    tabla_contrastes.columns = ["Coeficiente", "Error estándar", "t", "p", "IC 95 % inferior", "IC 95 % superior"]
    print(f"\nContrastes bilaterales H0: β = 0 en el modelo completo (gl = {completo.df_resid:.0f})")
    print(tabla_contrastes.to_string(
        float_format="%.8f", formatters={"t": "{:.4f}".format, "p": "{:.3e}".format}
    ))


def graficar_qq_residuos(
    residuos: pd.DataFrame, *, periodo: str, archivo: str,
    etiquetas_y: tuple[str, str] | None = None,
) -> None:
    figura = Figure(figsize=(9.4, 4.8), layout="constrained")
    ejes = figura.subplots(ncols=2, sharex=True, sharey=etiquetas_y is None)
    for eje, (modelo, errores), color in zip(ejes, residuos.items(), [COLOR_S1, COLOR_MULTIPLE]):
        (teoricos, observados), (pendiente, intercepto, _) = probplot(errores, dist="norm")
        eje.set_axisbelow(True)
        eje.grid(alpha=0.22)
        eje.plot(
            teoricos, intercepto + pendiente * teoricos, color=COLOR_REFERENCIA,
            linewidth=1.3, linestyle="--", label="Referencia normal",
        )
        eje.scatter(teoricos, observados, s=12, alpha=0.65, linewidths=0, color=color)
        eje.set_title(modelo)

    ejes[0].legend(loc="lower right", frameon=False)
    figura.suptitle(f"Q–Q normal de los residuos en {periodo} (n = {len(residuos)})")
    figura.supxlabel("Cuantiles teóricos de la normal estándar")
    if etiquetas_y is None:
        figura.supylabel("CO observado − CO estimado (mg/m³)")
    else:
        for eje, etiqueta in zip(ejes, etiquetas_y):
            eje.set_ylabel(etiqueta)
    ruta = GRAFICOS / archivo
    figura.savefig(ruta, dpi=220)
    print(f"\nGráfico Q–Q guardado en {ruta}")


def preparar_indice_sensores(
    ajuste: pd.DataFrame, evaluacion: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    sensores = [PREDICTOR, PREDICTOR_S5]
    media = ajuste[sensores].mean()
    desviacion = ajuste[sensores].std(ddof=1)
    if desviacion.eq(0).any():
        raise ValueError("S1 y S5 deben variar durante el ajuste para construir el índice.")

    indice_ajuste = ((ajuste[sensores] - media) / desviacion).mean(axis=1)
    indice_evaluacion = ((evaluacion[sensores] - media) / desviacion).mean(axis=1)
    predictores = [INDICE_SENSORES] + [
        columna for columna in PREDICTORES_MULTIPLES if columna not in sensores
    ]
    return (
        ajuste.assign(**{INDICE_SENSORES: indice_ajuste}),
        evaluacion.assign(**{INDICE_SENSORES: indice_evaluacion}),
        predictores,
    )


def evaluar_indice_sensores(datos: pd.DataFrame) -> None:
    entrenamiento, prueba_final = dividir_muestra(datos, PREDICTORES_MULTIPLES)
    ajuste, validacion = dividir_muestra(entrenamiento, PREDICTORES_MULTIPLES)
    residuos_prueba = pd.DataFrame(index=prueba_final.index)

    for etapa, horas_ajuste, horas_evaluacion in [
        ("Validación", ajuste, validacion),
        ("Prueba final", entrenamiento, prueba_final),
    ]:
        ajuste_indice, evaluacion_indice, predictores_indice = preparar_indice_sensores(
            horas_ajuste, horas_evaluacion,
        )

        resultados = {}
        for nombre, muestra_ajuste, muestra_evaluacion, predictores in [
            ("S1 y S5 separados", horas_ajuste, horas_evaluacion, PREDICTORES_MULTIPLES),
            (INDICE_SENSORES, ajuste_indice, evaluacion_indice, predictores_indice),
        ]:
            modelo = ajustar_ols(muestra_ajuste, predictores)
            estimado = predecir(modelo, muestra_evaluacion, predictores)
            resultados[nombre] = calcular_metricas(muestra_evaluacion[TARGET], estimado)
            if horas_evaluacion is prueba_final:
                residuos_prueba[nombre] = prueba_final[TARGET] - estimado

        tabla = pd.DataFrame.from_dict(resultados, orient="index").rename_axis("Modelo")
        rmse = tabla["RMSE (mg/m³)"]
        rmse_referencia = rmse.loc["S1 y S5 separados"]
        diferencia_rmse = rmse - rmse_referencia
        tabla["Δ RMSE (mg/m³)"] = diferencia_rmse
        tabla["Δ RMSE (%)"] = 100 * diferencia_rmse / rmse_referencia
        print(
            f"\n{etapa} ({len(horas_ajuste)} horas de ajuste, "
            f"{len(horas_evaluacion)} de evaluación)"
        )
        print(tabla.to_string(float_format="%.4f", formatters={
            "Δ RMSE (mg/m³)": "{:+.4f}".format,
            "Δ RMSE (%)": "{:+.2f}".format,
        }))
    graficar_qq_residuos(
        residuos_prueba, periodo="prueba final", archivo="co-qq-residuos-indice.png",
    )


def ajustar_box_cox(
    ajuste: pd.DataFrame, predictores: list[str],
) -> tuple[float, RegressionResultsWrapper]:
    observado = ajuste[TARGET].to_numpy()
    if (observado <= 0).any():
        raise ValueError("Box–Cox requiere concentraciones positivas en el ajuste.")
    n = len(observado)
    suma_log = np.log(observado).sum()

    def ajustar_potencia(potencia: float) -> RegressionResultsWrapper:
        transformado = ajuste.assign(**{TARGET: boxcox(observado, potencia)})
        return ajustar_ols(transformado, predictores)

    def menos_log_verosimilitud(potencia: float) -> float:
        scr = ajustar_potencia(potencia).ssr
        return (n / 2) * log(scr / n) - (potencia - 1) * suma_log

    resultado = minimize_scalar(menos_log_verosimilitud, bracket=(-1.0, 1.0))
    if not resultado.success:
        raise RuntimeError(f"No se pudo estimar lambda de Box–Cox: {resultado.message}")
    potencia = float(resultado.x)
    return potencia, ajustar_potencia(potencia)


def graficar_residuos_box_cox(
    ajustados: pd.DataFrame, residuos: pd.DataFrame, etiquetas_y: tuple[str, str],
) -> None:
    figura = Figure(figsize=(9.4, 4.8), layout="constrained")
    ejes = figura.subplots(ncols=2)
    etiquetas_x = ("CO ajustado (mg/m³)", "CO ajustado (escala Box–Cox)")
    for eje, nombre, color, etiqueta_x, etiqueta_y in zip(
        ejes, ajustados.columns, [COLOR_S1, COLOR_MULTIPLE], etiquetas_x, etiquetas_y,
    ):
        eje.set_axisbelow(True)
        eje.grid(alpha=0.22)
        eje.axhline(0, color=COLOR_REFERENCIA, linewidth=1, linestyle="--")
        eje.scatter(ajustados[nombre], residuos[nombre], s=12, alpha=0.32, color=color, linewidths=0)
        eje.set(title=nombre, xlabel=etiqueta_x, ylabel=etiqueta_y)

    figura.suptitle(f"Residuos frente a valores ajustados en validación (n = {len(residuos)})")
    ruta = GRAFICOS / "co-box-cox-residuos-validacion.png"
    figura.savefig(ruta, dpi=220)
    print(f"Gráfico de residuos guardado en {ruta}")


def evaluar_box_cox_indice(datos: pd.DataFrame) -> None:
    entrenamiento, reserva = dividir_muestra(datos, PREDICTORES_MULTIPLES)
    ajuste, validacion = dividir_muestra(entrenamiento, PREDICTORES_MULTIPLES)
    ajuste, validacion, predictores = preparar_indice_sensores(ajuste, validacion)
    observado = validacion[TARGET]
    if observado.le(0).any():
        raise ValueError("Box–Cox requiere concentraciones positivas en la validación.")

    original = ajustar_ols(ajuste, predictores)
    potencia, transformado = ajustar_box_cox(ajuste, predictores)
    nombre_box_cox = f"{INDICE_SENSORES} con Box–Cox"
    ajustados = pd.DataFrame({
        INDICE_SENSORES: predecir(original, validacion, predictores),
        nombre_box_cox: predecir(transformado, validacion, predictores),
    })
    invertido = inv_boxcox(ajustados[nombre_box_cox], potencia)
    if not np.isfinite(invertido).all():
        raise ValueError("La inversa de Box–Cox produjo predicciones fuera de su dominio finito.")

    residuos = pd.DataFrame({
        INDICE_SENSORES: observado - ajustados[INDICE_SENSORES],
        nombre_box_cox: boxcox(observado, potencia) - ajustados[nombre_box_cox],
    })
    metricas = pd.DataFrame.from_dict({
        INDICE_SENSORES: calcular_metricas(observado, ajustados[INDICE_SENSORES]),
        nombre_box_cox: calcular_metricas(observado, invertido),
    }, orient="index")[["MAE (mg/m³)", "RMSE (mg/m³)"]]

    desviaciones = pd.DataFrame({
        nombre: residuos[nombre].groupby(pd.qcut(ajustados[nombre], 5, labels=False) + 1).std()
        for nombre in ajustados
    }).rename_axis("Quintil del valor ajustado")
    desviaciones.loc["Razón máx./mín."] = desviaciones.max() / desviaciones.min()

    print(f"Ajuste: {len(ajuste)} horas | Validación: {len(validacion)} | Prueba final reservada: {len(reserva)}")
    print(f"Lambda de Box–Cox estimado en ajuste: {potencia:.6f}")
    print("\nErrores de validación en la escala original del CO")
    print(metricas.rename_axis("Modelo").to_string(float_format="%.4f"))
    print("\nDesviación estándar de los residuos de validación en la escala de cada modelo")
    print(desviaciones.to_string(float_format="%.4f"))

    etiquetas_y = ("Residuo (mg/m³)", "Residuo (escala Box–Cox)")
    graficar_qq_residuos(
        residuos, periodo="validación", archivo="co-box-cox-qq-validacion.png", etiquetas_y=etiquetas_y,
    )
    graficar_residuos_box_cox(ajustados, residuos, etiquetas_y)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument(
        "--diagnostico-sensores", action="store_true",
        help="Compara S1 y S5 dentro del entrenamiento original y reserva la prueba final.",
    )
    modos.add_argument(
        "--indice-sensores", action="store_true",
        help="Compara el índice S1–S5 con los sensores separados en validación y prueba final.",
    )
    modos.add_argument(
        "--box-cox-indice", action="store_true",
        help="Compara el índice S1–S5 con y sin Box–Cox en la validación cronológica.",
    )
    argumentos = parser.parse_args()
    datos = pd.read_csv(CSV, parse_dates=["timestamp"])
    datos_ordenados = datos.set_index("timestamp").sort_index()
    if not datos_ordenados.index.is_unique or datos_ordenados.index.hasnans:
        raise ValueError("Cada observación debe tener una marca de tiempo válida y única.")
    if argumentos.diagnostico_sensores:
        diagnosticar_multicolinealidad(datos_ordenados)
        return
    if argumentos.indice_sensores:
        evaluar_indice_sensores(datos_ordenados)
        return
    if argumentos.box_cox_indice:
        evaluar_box_cox_indice(datos_ordenados)
        return

    print("Primeras cinco filas (head)")
    print(datos.head().to_string(index=False))
    print("\nÚltimas cinco filas (tail)")
    print(datos.tail().to_string(index=False))

    ajuste, prueba = dividir_muestra(datos_ordenados, [PREDICTOR])
    modelo = ajustar_ols(ajuste, [PREDICTOR])
    print(f"\nModelo original: {TARGET} ~ {PREDICTOR}")
    print(f"Filas omitidas por valores faltantes en el par: {len(datos) - len(ajuste) - len(prueba)}")
    mostrar_periodos(ajuste, prueba)
    print(modelo.summary())

    print("\nValores p del ajuste")
    for termino in modelo.params.index:
        print(f"{termino}: {formatear_valor_p(modelo, termino)}")

    print(f"\nEvaluación en las últimas {len(prueba)} observaciones válidas")
    estimado = predecir(modelo, prueba, [PREDICTOR])
    for metrica, valor in calcular_metricas(prueba[TARGET], estimado).items():
        print(f"{metrica}: {valor:.4f}")

    comparar_modelos(datos_ordenados, ajuste, prueba)
    explorar_todos_los_predictores(datos_ordenados, modelo)
    graficar_dispersion(ajuste, prueba, modelo, PREDICTOR, "co-s1-dispersion.png")


if __name__ == "__main__":
    main()
