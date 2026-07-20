"""
Módulo 9 — Backtesting walk-forward.

Evalúa, sobre las últimas `dias_backtesting` fechas (default 60) de cada
lotería activa, si el enfoque de predicción hace mejor que el baseline
uniforme.

Walk-forward real: en cada paso solo se usan datos estrictamente
anteriores al sorteo que se está prediciendo (sin look-ahead). Por costo
computacional, el componente usado en backtesting es una versión reducida
del ensemble completo (Módulo 7): promedio de Markov granular/agrupado
(según viabilidad, recalculado con los datos truncados en cada paso) y
GAP normalizado, con piso uniforme — se documenta esta simplificación
explícitamente porque el ensemble completo (con horario e inter-lotería)
recalculado sorteo a sorteo sobre 15 loterías sería prohibitivamente
costoso para este entregable.

Persistencia: se guarda en `output/predicciones.csv` (ver README —
Mensaje 1: se optó por archivo en vez de tabla `predicciones` de BD, dado
que este proyecto no abre conexión a base de datos).

Métricas: Top-1 y Top-5 accuracy vs. baseline 1/N_efectivo y 5/N_efectivo
respectivamente, usando el N_efectivo real de cada lotería (38 en Grupo A,
no 37).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from modulos.descriptivo import gap_por_numero
from modulos.markov import decidir_estrategia_markov, matriz_transicion_granular, markov_agrupado


def _secuencia_cronologica_hasta(df: pd.DataFrame, orden_ascendente: bool, hasta_fila_flat: int) -> np.ndarray:
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    secuencia = df_cron.values.ravel()
    secuencia = secuencia[:hasta_fila_flat]
    return secuencia[~pd.isna(secuencia)].astype(int)


def _distribucion_reducida(
    df_truncado: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    orden_ascendente: bool,
) -> dict[int, float]:
    """Markov (granular si viable, si no agrupado repartido) + GAP + uniforme, promedio simple."""
    n_validos = int(df_truncado.notna().sum().sum())
    obs_celda = n_validos / (n_efectivo ** 2) if n_efectivo else 0
    estrategia = decidir_estrategia_markov(obs_celda)

    secuencia = _secuencia_cronologica_hasta(df_truncado, orden_ascendente, df_truncado.size)
    uniforme = {v: 1 / n_efectivo for v in numeros_observados}
    if len(secuencia) == 0:
        return uniforme

    estado_actual = int(secuencia[-1])

    if estrategia["modo"] == "granular":
        res = matriz_transicion_granular(df_truncado, numeros_observados, orden_ascendente, estrategia["alpha"])
        idx_estado = res["estados"].index(estado_actual)
        dist_markov = {v: float(p) for v, p in zip(numeros_observados, res["P"][idx_estado])}
    else:
        agrup = markov_agrupado(df_truncado, numeros_observados, orden_ascendente)
        mapa = agrup["clasificacion_actual"]
        idx_estado = agrup["estados"].index(agrup["estado_actual"])
        fila = agrup["P"][idx_estado]
        conteo_por_bin = pd.Series(list(mapa.values())).value_counts()
        dist_markov = {}
        for v in numeros_observados:
            bin_v = str(mapa.get(v, "Neutro"))
            n_en_bin = int(conteo_por_bin.get(bin_v, 1)) or 1
            dist_markov[v] = float(fila[agrup["estados"].index(bin_v)] / n_en_bin)

    gap_df = gap_por_numero("_bt", df_truncado, numeros_observados, n_efectivo, orden_ascendente)
    gap_serie = gap_df.set_index("numero")["gap_normalizado"].reindex(numeros_observados)
    gap_serie = gap_serie.fillna(gap_serie.median() if gap_serie.notna().any() else 1.0).clip(lower=0.01)
    dist_gap = (gap_serie / gap_serie.sum()).to_dict()

    combinado = {
        v: (dist_markov.get(v, uniforme[v]) + dist_gap.get(v, uniforme[v]) + uniforme[v]) / 3
        for v in numeros_observados
    }
    total = sum(combinado.values())
    return {k: v / total for k, v in combinado.items()}


def backtest_loteria(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    orden_ascendente: bool,
    dias_backtesting: int = 60,
) -> pd.DataFrame:
    """
    Ejecuta walk-forward sobre las últimas `dias_backtesting` filas
    (fechas) de `df`, prediciendo cada celda (fecha, horario) usando solo
    datos estrictamente anteriores.
    """
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    n_filas = df_cron.shape[0]
    inicio = max(0, n_filas - dias_backtesting)

    resultados = []
    m_cols = df_cron.shape[1]
    for fila_idx in range(inicio, n_filas):
        historico = df_cron.iloc[:fila_idx]
        if historico.notna().sum().sum() < n_efectivo:
            continue
        dist = _distribucion_reducida(historico, numeros_observados, n_efectivo, orden_ascendente)
        ranking = sorted(dist.items(), key=lambda kv: kv[1], reverse=True)
        top1 = ranking[0][0]
        top5 = {v for v, _ in ranking[:5]}

        for col_idx, horario in enumerate(df_cron.columns):
            real = df_cron.iloc[fila_idx, col_idx]
            if pd.isna(real):
                continue
            real = int(real)
            resultados.append({
                "loteria": loteria,
                "fecha": df_cron.index[fila_idx],
                "horario": horario,
                "valor_real": real,
                "top1_predicho": top1,
                "acierto_top1": real == top1,
                "acierto_top5": real in top5,
                "n_efectivo": n_efectivo,
            })

    out = pd.DataFrame(resultados)
    return out


def metricas_backtesting(resultados: pd.DataFrame) -> dict:
    """Top-1 y Top-5 accuracy observada vs. baseline uniforme."""
    if resultados.empty:
        return {"n_predicciones": 0}
    n = len(resultados)
    n_efectivo_prom = resultados["n_efectivo"].iloc[0]
    return {
        "n_predicciones": n,
        "top1_accuracy": float(resultados["acierto_top1"].mean()),
        "top1_baseline": 1 / n_efectivo_prom,
        "top5_accuracy": float(resultados["acierto_top5"].mean()),
        "top5_baseline": min(5 / n_efectivo_prom, 1.0),
    }


def ejecutar_backtesting(
    matrices_loterias: dict[str, pd.DataFrame],
    tabla_caracterizacion: pd.DataFrame,
    dias_backtesting: int,
    output_csv_path: str,
) -> pd.DataFrame:
    """Corre backtest_loteria para todas las loterías activas y persiste en CSV."""
    activas = tabla_caracterizacion[tabla_caracterizacion["activa"]]
    todos = []
    resumen = []
    for _, row in activas.iterrows():
        loteria = row["loteria"]
        df = matrices_loterias[loteria]
        res = backtest_loteria(
            loteria, df, row["numeros_observados"], row["N_efectivo"],
            row["orden_ascendente"], dias_backtesting,
        )
        if not res.empty:
            todos.append(res)
        m = metricas_backtesting(res)
        m["loteria"] = loteria
        resumen.append(m)

    predicciones = pd.concat(todos, ignore_index=True) if todos else pd.DataFrame()
    predicciones.to_csv(output_csv_path, index=False)

    print("=" * 100)
    print(f"MÓDULO 9 — BACKTESTING WALK-FORWARD ({dias_backtesting} días)")
    print("=" * 100)
    print(pd.DataFrame(resumen).to_string(index=False))
    print(f"Predicciones guardadas en: {output_csv_path}")

    return predicciones
