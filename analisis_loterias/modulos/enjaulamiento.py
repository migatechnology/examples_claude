"""
Módulo 5 — Falacia del jugador ("enjaulamiento" / madurez de números).

5.1 Test empírico: P(salir | GAP en bucket) vs. 1/N_efectivo, por bucket
    de GAP, con test binomial exacto.
5.2 Score de madurez, activo únicamente si 5.1 encontró evidencia
    estadística; si no, se marca explícitamente como descriptivo.

El 99 (Ballena) se incluye en el análisis exactamente igual que cualquier
otro valor observado — no recibe bucket ni tratamiento especial.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from config import ALPHA_SIGNIFICANCIA
from modulos.codificacion import nombre_semantico

BUCKETS_GAP = [(0, 5), (6, 10), (11, 20), (21, 50), (51, np.inf)]


def _secuencia_cronologica(df: pd.DataFrame, orden_ascendente: bool) -> np.ndarray:
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    secuencia = df_cron.values.ravel()
    return secuencia[~pd.isna(secuencia)].astype(int)


def _bucket(gap: int) -> str:
    for lo, hi in BUCKETS_GAP:
        if lo <= gap <= hi:
            return f"{lo}-{hi if hi != np.inf else '∞'}"
    return "desconocido"


def test_empirico_gap(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    orden_ascendente: bool,
) -> pd.DataFrame:
    """
    5.1 — Para cada número, recorre la secuencia cronológica y, en cada
    posición donde ese número podría "salir" (cualquier sorteo), calcula
    el GAP acumulado desde su última aparición. Bucketiza ese GAP y
    contrasta la tasa empírica de "sale en el siguiente sorteo dado este
    GAP" contra 1/N_efectivo con un binomial exacto.

    Retorna una fila por (numero, bucket) con: n_oportunidades,
    n_aciertos, p_valor, significativo.
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    n = len(secuencia)
    p0 = 1 / n_efectivo

    filas = []
    for numero in numeros_observados:
        ultima_aparicion = -1
        registros = []  # (bucket, salio_bool)
        for t in range(n):
            gap_actual = t - ultima_aparicion - 1
            registros.append((_bucket(gap_actual), secuencia[t] == numero))
            if secuencia[t] == numero:
                ultima_aparicion = t

        reg_df = pd.DataFrame(registros, columns=["bucket", "salio"])
        for bucket, grupo in reg_df.groupby("bucket"):
            n_oport = len(grupo)
            n_aciertos = int(grupo["salio"].sum())
            if n_oport == 0:
                continue
            res = stats.binomtest(n_aciertos, n_oport, p0, alternative="two-sided")
            filas.append({
                "loteria": loteria,
                "numero": numero,
                "animal": nombre_semantico(numero, loteria),
                "bucket_gap": bucket,
                "n_oportunidades": n_oport,
                "n_aciertos": n_aciertos,
                "freq_obs": n_aciertos / n_oport,
                "freq_esp": p0,
                "p_valor": res.pvalue,
                "significativo": res.pvalue < ALPHA_SIGNIFICANCIA,
            })

    return pd.DataFrame(filas)


def score_madurez(
    loteria: str,
    tabla_gap_actual: pd.DataFrame,
    test_empirico: pd.DataFrame,
) -> dict:
    """
    5.2 — Score de madurez con evidencia.

    Solo se activa (interpretación causal / accionable) si `test_empirico`
    tiene al menos un resultado significativo para esta lotería. Si no,
    el score se calcula igual (es puramente descriptivo: gap_normalizado
    ya viene de descriptivo.gap_por_numero) pero se etiqueta explícitamente
    como sin sustento estadístico, tal como exige el encargo.
    """
    hay_evidencia = bool(test_empirico["significativo"].any()) if not test_empirico.empty else False

    ranking = tabla_gap_actual.copy()
    ranking["score_madurez"] = ranking["gap_normalizado"]

    if hay_evidencia:
        mensaje = (
            f"En {loteria}, el test empírico de enjaulamiento (Módulo 5.1) "
            "encontró al menos un bucket de GAP con desviación "
            "estadísticamente significativa respecto a 1/N_efectivo. El "
            "score de madurez tiene sustento estadístico limitado a esos "
            "buckets — no implica que el número esté 'forzado' a salir."
        )
    else:
        mensaje = (
            f"En {loteria}, el efecto enjaulamiento NO tiene sustento "
            "estadístico. El score de madurez es descriptivo."
        )

    return {
        "loteria": loteria,
        "hay_evidencia_estadistica": hay_evidencia,
        "mensaje": mensaje,
        "ranking": ranking.sort_values("score_madurez", ascending=False,
                                        na_position="last").reset_index(drop=True),
    }
