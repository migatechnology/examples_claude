"""
Módulo 6 — Análisis inter-lotería.

Solo considera loterías con `activa=True` (Módulo 1). Alinea por fecha y
por horario normalizado (Módulo 0B). El 99 (Ballena) se cuenta como
cualquier otro valor en coincidencias y en calientes compartidos.

6.1 Coincidencias por día/valor entre loterías.
6.2 Test de dependencia entre pares del mismo grupo estadístico (A con A,
    C con C — nunca se mezcla A con C porque N_efectivo difiere demasiado
    para que la comparación sea significativa).
6.3 Hot compartidos: valores calientes (Módulo 3.4) en >= K loterías del
    mismo grupo simultáneamente.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd

from config import SEED
from modulos.codificacion import nombre_semantico
from modulos.util_horarios import normalizar_horarios_dataframe


def _preparar_df_normalizado(df: pd.DataFrame) -> pd.DataFrame:
    """Copia con columnas de horario normalizadas e índice de fecha parseado."""
    out = normalizar_horarios_dataframe(df)
    out.index = pd.to_datetime(pd.Series(df.index), errors="coerce").values
    return out


def coincidencias_por_dia(
    matrices_loterias: dict[str, pd.DataFrame],
    tabla_caracterizacion: pd.DataFrame,
) -> pd.DataFrame:
    """
    6.1 — Para cada día y cada valor observado, cuenta en cuántas loterías
    activas apareció ese valor (sumando sobre todos los horarios del día).

    Retorna: fecha, numero, n_loterias_coincidentes, loterias (list).
    """
    activas = tabla_caracterizacion[tabla_caracterizacion["activa"]]["loteria"].tolist()

    registros = []
    for loteria in activas:
        df = _preparar_df_normalizado(matrices_loterias[loteria])
        for fecha, fila in df.iterrows():
            for valor in fila.dropna().astype(int):
                registros.append({"fecha": fecha, "numero": int(valor), "loteria": loteria})

    if not registros:
        return pd.DataFrame(columns=["fecha", "numero", "n_loterias_coincidentes", "loterias"])

    reg_df = pd.DataFrame(registros)
    agrupado = reg_df.groupby(["fecha", "numero"])["loteria"].agg(
        n_loterias_coincidentes="nunique", loterias=lambda s: sorted(set(s))
    ).reset_index()
    return agrupado.sort_values(
        ["n_loterias_coincidentes", "fecha"], ascending=[False, False]
    ).reset_index(drop=True)


def _secuencia_por_loteria(matrices_loterias: dict, loteria: str, orden_ascendente: bool) -> np.ndarray:
    df = matrices_loterias[loteria]
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    secuencia = df_cron.values.ravel()
    return secuencia[~pd.isna(secuencia)].astype(int)


def test_dependencia_pares(
    matrices_loterias: dict[str, pd.DataFrame],
    tabla_caracterizacion: pd.DataFrame,
    n_permutaciones: int = 10_000,
) -> pd.DataFrame:
    """
    6.2 — Test permutacional de dependencia por pares, solo dentro del
    mismo grupo (A-A, C-C; nunca A-C). Compara, para pares de loterías
    activas con el mismo horario disponible, si la co-ocurrencia diaria de
    un mismo valor excede lo esperable por azar.

    Estadístico: conteo total de coincidencias diarias (mismo valor, mismo
    día, en ambas loterías) sobre las fechas comunes. Se permuta la
    asignación fecha->valor de una de las dos series (rompiendo el vínculo
    temporal, preservando la distribución marginal de valores).
    """
    activas = tabla_caracterizacion[tabla_caracterizacion["activa"]]
    rng = np.random.default_rng(SEED)

    resultados = []
    for grupo, sub in activas.groupby("grupo"):
        loterias_grupo = sub["loteria"].tolist()
        if len(loterias_grupo) < 2:
            continue
        for lot_a, lot_b in combinations(loterias_grupo, 2):
            df_a = _preparar_df_normalizado(matrices_loterias[lot_a])
            df_b = _preparar_df_normalizado(matrices_loterias[lot_b])

            fechas_comunes = df_a.index.intersection(df_b.index)
            cols_comunes = df_a.columns.intersection(df_b.columns)
            if len(fechas_comunes) < 30 or len(cols_comunes) == 0:
                continue

            a = df_a.loc[fechas_comunes, cols_comunes].values.ravel()
            b = df_b.loc[fechas_comunes, cols_comunes].values.ravel()
            mascara = ~(pd.isna(a) | pd.isna(b))
            a, b = a[mascara].astype(int), b[mascara].astype(int)
            if len(a) < 30:
                continue

            coincidencias_obs = int(np.sum(a == b))

            b_perm = b.copy()
            coincidencias_perm = np.empty(n_permutaciones)
            for i in range(n_permutaciones):
                rng.shuffle(b_perm)
                coincidencias_perm[i] = np.sum(a == b_perm)

            pval = float((np.sum(coincidencias_perm >= coincidencias_obs) + 1) / (n_permutaciones + 1))

            resultados.append({
                "grupo": grupo,
                "loteria_a": lot_a,
                "loteria_b": lot_b,
                "n_observaciones_comunes": len(a),
                "coincidencias_observadas": coincidencias_obs,
                "coincidencias_esperadas_perm": float(np.mean(coincidencias_perm)),
                "p_valor": pval,
                "significativo": pval < 0.05,
            })

    return pd.DataFrame(resultados).sort_values("p_valor").reset_index(drop=True) if resultados else pd.DataFrame(resultados)


def hot_compartidos(
    calientes_por_loteria: dict[str, pd.DataFrame],
    tabla_caracterizacion: pd.DataFrame,
    k_minimo: int = 3,
) -> pd.DataFrame:
    """
    6.3 — Valores significativamente calientes (Módulo 3.4, `estado ==
    'caliente'` y `significativo == True`) en >= k_minimo loterías activas
    del mismo grupo, simultáneamente.

    `calientes_por_loteria`: dict {loteria: df_calientes_frios} (salida de
    inferencial.calientes_frios).
    """
    grupo_de = tabla_caracterizacion.set_index("loteria")["grupo"].to_dict()
    activa_de = tabla_caracterizacion.set_index("loteria")["activa"].to_dict()

    registros = []
    for loteria, df_cf in calientes_por_loteria.items():
        if not activa_de.get(loteria, False):
            continue
        calientes = df_cf[(df_cf["estado"] == "caliente") & (df_cf["significativo"])]
        for _, fila in calientes.iterrows():
            registros.append({
                "grupo": grupo_de.get(loteria),
                "numero": fila["numero"],
                "animal": fila["animal"],
                "loteria": loteria,
            })

    if not registros:
        return pd.DataFrame(columns=["grupo", "numero", "animal", "n_loterias", "loterias", "etiqueta_reporte"])

    reg_df = pd.DataFrame(registros)
    agrupado = reg_df.groupby(["grupo", "numero", "animal"])["loteria"].agg(
        n_loterias="nunique", loterias=lambda s: sorted(set(s))
    ).reset_index()
    compartidos = agrupado[agrupado["n_loterias"] >= k_minimo].copy()

    def _etiqueta(row):
        return (
            f"El número {row['numero']} ({row['animal']}) está caliente "
            f"compartido en {row['n_loterias']} loterías del Grupo "
            f"{row['grupo']}: {', '.join(row['loterias'])}."
        )

    if not compartidos.empty:
        compartidos["etiqueta_reporte"] = compartidos.apply(_etiqueta, axis=1)

    return compartidos.sort_values("n_loterias", ascending=False).reset_index(drop=True)
