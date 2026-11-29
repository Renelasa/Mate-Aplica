"""Regresión de CO con el sensor PT08.S1. Requiere pandas y statsmodels."""

from math import sqrt
from pathlib import Path

import pandas as pd
import statsmodels.api as sm


CSV = Path(__file__).with_name("air_quality_limpio.csv")
PREDICTOR = "PT08.S1(CO)"
TARGET = "CO(GT)"


def main() -> None:
    datos = pd.read_csv(CSV)
    print("Primeras cinco filas (head)")
    print(datos.head().to_string(index=False))
    print("\nÚltimas cinco filas (tail)")
    print(datos.tail().to_string(index=False))

    pares = datos.sort_values("timestamp")[[PREDICTOR, TARGET]].dropna()
    corte = int(0.8 * len(pares))
    ajuste = pares.iloc[:corte]
    prueba = pares.iloc[corte:]

    x_ajuste = sm.add_constant(ajuste[[PREDICTOR]], has_constant="add")
    modelo = sm.OLS(ajuste[TARGET], x_ajuste).fit()
    print(f"\nModelo: {TARGET} ~ {PREDICTOR}")
    print(f"Filas omitidas por valores faltantes en el par: {len(datos) - len(pares)}")
    print(modelo.summary())

    print("\nValores p del ajuste")
    for coeficiente, valor_p in modelo.pvalues.items():
        valor = f"{valor_p:.3e}" if valor_p > 0 else "< 1e-300"
        print(f"{coeficiente}: {valor}")

    x_prueba = sm.add_constant(prueba[[PREDICTOR]], has_constant="add")
    co_observado = prueba[TARGET]
    co_estimado = modelo.predict(x_prueba)
    mse = (co_observado - co_estimado).pow(2).mean()
    r2 = 1 - mse / co_observado.var(ddof=0)

    print(f"\nEvaluación en las últimas {len(prueba)} observaciones válidas")
    print(f"RMSE: {sqrt(mse):.4f} mg/m³")
    print(f"R²: {r2:.4f}")


if __name__ == "__main__":
    main()
