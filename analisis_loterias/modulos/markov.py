"""
Módulo 4 — Cadenas de Markov.

4.0 Decisión por lotería (granular Jeffreys/Laplace vs. solo agrupado).
4.1 Matriz de transición granular (suavizado bayesiano).
4.2 Test de la matriz de transición vs. uniforme.
4.3 Markov agrupado (Caliente/Neutro/Frío, siempre viable).
4.4-4.5 Vector de distribución para el sorteo N+1.

Estados: `numeros_observados` (incluye 99=Ballena como estado más). NaN se
excluye de la secuencia de transiciones (no se imputa: un NaN simplemente
no genera una transición saliente ni entrante).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from config import (
    ALPHA_JEFFREYS,
    ALPHA_LAPLACE,
    ALPHA_SIGNIFICANCIA,
    MARKOV_OBS_MIN_GRANULAR_JEFFREYS,
    MARKOV_OBS_MIN_GRANULAR_LAPLACE,
)
from modulos.codificacion import nombre_semantico


def _secuencia_cronologica(df: pd.DataFrame, orden_ascendente: bool) -> np.ndarray:
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    secuencia = df_cron.values.ravel()
    return secuencia[~pd.isna(secuencia)].astype(int)


def decidir_estrategia_markov(obs_por_celda: float) -> dict:
    """4.0 — Decide granular (Jeffreys/Laplace) o solo agrupado."""
    if obs_por_celda >= MARKOV_OBS_MIN_GRANULAR_JEFFREYS:
        return {"modo": "granular", "alpha": ALPHA_JEFFREYS, "metodo": "Jeffreys"}
    if obs_por_celda >= MARKOV_OBS_MIN_GRANULAR_LAPLACE:
        return {"modo": "granular", "alpha": ALPHA_LAPLACE, "metodo": "Laplace",
                "warning": "obs/celda entre 2 y 5: suavizado Laplace (más "
                           "conservador que Jeffreys) por baja densidad de datos."}
    return {"modo": "solo_agrupado", "alpha": None, "metodo": None,
            "warning": "obs/celda < 2: se omite Markov granular por completo."}


def matriz_transicion_granular(
    df: pd.DataFrame,
    numeros_observados: list[int],
    orden_ascendente: bool,
    alpha: float,
) -> dict:
    """
    4.1 — Matriz de transición P (n_ef x n_ef) con suavizado bayesiano
    (Dirichlet(alpha) por fila): P[i,j] = (conteo[i,j] + alpha) / (fila_i + alpha*n_ef).
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    n_ef = len(numeros_observados)
    idx = {v: i for i, v in enumerate(numeros_observados)}

    conteos = np.zeros((n_ef, n_ef), dtype=float)
    if len(secuencia) >= 2:
        origenes = np.array([idx[v] for v in secuencia[:-1]])
        destinos = np.array([idx[v] for v in secuencia[1:]])
        flat = origenes * n_ef + destinos
        conteos = np.bincount(flat, minlength=n_ef * n_ef).astype(float).reshape(n_ef, n_ef)

    fila_sum = conteos.sum(axis=1, keepdims=True)
    P = (conteos + alpha) / (fila_sum + alpha * n_ef)

    return {"P": P, "conteos": conteos, "estados": list(numeros_observados)}


def test_transicion_vs_uniforme(conteos: np.ndarray, numeros_observados: list[int]) -> dict:
    """4.2 — Chi² global sobre la tabla de transición cruda vs. uniforme."""
    n_ef = len(numeros_observados)
    total = conteos.sum()
    if total == 0:
        return {"p_valor": np.nan, "significativo": False}
    esperado = np.full_like(conteos, total / (n_ef * n_ef))
    with np.errstate(divide="ignore", invalid="ignore"):
        chi2_stat = np.nansum(np.where(esperado > 0, (conteos - esperado) ** 2 / esperado, 0))
    df_libertad = n_ef * n_ef - 1
    pval = 1 - stats.chi2.cdf(chi2_stat, df_libertad)
    return {
        "estadistico": float(chi2_stat),
        "grados_libertad": df_libertad,
        "p_valor": float(pval),
        "significativo": pval < ALPHA_SIGNIFICANCIA,
    }


def _bins_caliente_neutro_frio(df: pd.DataFrame, numeros_observados: list[int],
                                orden_ascendente: bool, ventana: int = 30) -> pd.Series:
    """
    Clasifica cada número como Caliente/Neutro/Frío según su frecuencia en
    una ventana rolling de los últimos `ventana` sorteos (aplanados),
    comparada por percentil contra los demás números.
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    ventana_efectiva = secuencia[-ventana * df.shape[1]:] if len(secuencia) else secuencia
    conteos = pd.Series(ventana_efectiva).value_counts().reindex(numeros_observados, fill_value=0)
    if conteos.sum() == 0 or conteos.nunique() == 1:
        return pd.Series("Neutro", index=numeros_observados)
    p33, p66 = conteos.quantile([1 / 3, 2 / 3])
    etiquetas = pd.cut(conteos, bins=[-np.inf, p33, p66, np.inf],
                        labels=["Frío", "Neutro", "Caliente"])
    return etiquetas


def markov_agrupado(
    df: pd.DataFrame,
    numeros_observados: list[int],
    orden_ascendente: bool,
) -> dict:
    """
    4.3 — Markov agrupado en 3 estados (Caliente/Neutro/Frío), siempre
    viable independientemente del tamaño de N_efectivo. Los bins se
    recalculan por posición temporal usando una ventana rolling de 30
    sorteos-fila (ver `_bins_caliente_neutro_frio`).
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    etiquetas_por_numero = _bins_caliente_neutro_frio(df, numeros_observados, orden_ascendente)
    mapa = etiquetas_por_numero.to_dict()

    estados_seq = np.array([str(mapa.get(v, "Neutro")) for v in secuencia])
    categorias = ["Frío", "Neutro", "Caliente"]
    idx = {c: i for i, c in enumerate(categorias)}

    conteos = np.zeros((3, 3), dtype=float)
    if len(estados_seq) >= 2:
        origenes = np.array([idx[s] for s in estados_seq[:-1]])
        destinos = np.array([idx[s] for s in estados_seq[1:]])
        flat = origenes * 3 + destinos
        conteos = np.bincount(flat, minlength=9).astype(float).reshape(3, 3)

    fila_sum = conteos.sum(axis=1, keepdims=True)
    P = np.divide(conteos, fila_sum, out=np.full_like(conteos, 1 / 3), where=fila_sum > 0)

    return {
        "P": P, "conteos": conteos, "estados": categorias,
        "clasificacion_actual": mapa,
        "estado_actual": estados_seq[-1] if len(estados_seq) else None,
    }


def vector_distribucion_siguiente(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    orden_ascendente: bool,
    obs_por_celda: float,
) -> dict:
    """
    4.4-4.5 — Distribución de probabilidad propuesta para el sorteo N+1,
    usando la fila de la matriz de transición correspondiente al estado
    actual (granular si es viable, agrupado en caso contrario).
    """
    estrategia = decidir_estrategia_markov(obs_por_celda)
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    if len(secuencia) == 0:
        return {"loteria": loteria, "modo": "sin_datos", "distribucion": None}

    estado_actual = int(secuencia[-1])

    if estrategia["modo"] == "granular":
        res = matriz_transicion_granular(df, numeros_observados, orden_ascendente, estrategia["alpha"])
        idx_estado = res["estados"].index(estado_actual)
        fila = res["P"][idx_estado]
        distribucion = {v: float(p) for v, p in zip(numeros_observados, fila)}
        test_p = test_transicion_vs_uniforme(res["conteos"], numeros_observados)
        return {
            "loteria": loteria,
            "modo": "granular",
            "metodo_suavizado": estrategia["metodo"],
            "estado_actual": estado_actual,
            "estado_actual_animal": nombre_semantico(estado_actual, loteria),
            "distribucion": distribucion,
            "test_vs_uniforme": test_p,
        }

    agrup = markov_agrupado(df, numeros_observados, orden_ascendente)
    estado_agrup = agrup["estado_actual"]
    idx_estado = agrup["estados"].index(estado_agrup)
    fila = agrup["P"][idx_estado]
    # Reparte la probabilidad de cada bin uniformemente entre los números
    # que actualmente pertenecen a ese bin (única forma de bajar de 3
    # estados a N_efectivo números sin inventar granularidad no soportada
    # por los datos).
    mapa = agrup["clasificacion_actual"]
    conteo_por_bin = pd.Series(list(mapa.values())).value_counts()
    distribucion = {}
    for numero in numeros_observados:
        bin_num = str(mapa.get(numero, "Neutro"))
        p_bin = fila[agrup["estados"].index(bin_num)]
        n_en_bin = int(conteo_por_bin.get(bin_num, 1)) or 1
        distribucion[numero] = float(p_bin / n_en_bin)

    return {
        "loteria": loteria,
        "modo": "agrupado",
        "estado_actual": estado_agrup,
        "distribucion": distribucion,
        "warning": estrategia.get("warning"),
    }
