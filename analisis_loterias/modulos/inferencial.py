"""
Módulo 3 — Análisis inferencial.

3.1 Chi² global por lotería (H0: uniforme sobre N_efectivo valores).
3.2 Independencia sorteos consecutivos (tabla N_efectivo x N_efectivo).
3.3 Runs test (Wald-Wolfowitz).
3.4 Números calientes/fríos con corrección multiple-testing.

Reproducibilidad: todas las rutinas Monte Carlo usan `np.random.default_rng(SEED)`.

Política de NaN: la secuencia aplanada para 3.2/3.3 descarta NaN (no se
imputa; un sorteo sin resultado simplemente no aporta una transición ni un
run).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from config import ALPHA_SIGNIFICANCIA, SEED
from modulos.codificacion import nombre_semantico, valor_para_estadistico_numerico


def _secuencia_cronologica(df: pd.DataFrame, orden_ascendente: bool) -> np.ndarray:
    df_cron = df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)
    secuencia = df_cron.values.ravel()
    return secuencia[~pd.isna(secuencia)].astype(int)


def chi2_global(loteria: str, df: pd.DataFrame, numeros_observados: list[int]) -> dict:
    """
    3.1 — H0: cada valor observado tiene p = 1/N_efectivo.
    Fallback a test G (log-likelihood ratio) si alguna celda esperada < 5.
    """
    valores = df.values.ravel()
    valores = valores[~pd.isna(valores)].astype(int)
    n = len(valores)
    n_ef = len(numeros_observados)
    esperado = n / n_ef

    conteos = pd.Series(valores).value_counts().reindex(numeros_observados, fill_value=0)
    obs = conteos.values
    esp = np.full(n_ef, esperado)

    usa_test_g = esperado < 5
    if usa_test_g:
        stat, pval = stats.power_divergence(obs, esp, lambda_="log-likelihood")
        test_usado = "G-test (celdas esperadas < 5)"
    else:
        stat, pval = stats.chisquare(obs, esp)
        test_usado = "chi2"

    return {
        "loteria": loteria,
        "test_usado": test_usado,
        "estadistico": float(stat),
        "p_valor": float(pval),
        "n_efectivo": n_ef,
        "n_sorteos_validos": n,
        "significativo": pval < ALPHA_SIGNIFICANCIA,
    }


def independencia_consecutivos(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    orden_ascendente: bool,
    grupo: str,
    n_permutaciones: int = 10_000,
) -> dict:
    """
    3.2 — Independencia entre sorteos consecutivos.

    Construye la tabla de transición N_efectivo x N_efectivo sobre la
    secuencia cronológica aplanada. Usa chi² clásico si las celdas
    esperadas son suficientes; si no (o si `grupo == "C"`, donde
    N_efectivo es grande y las celdas esperadas son bajas por diseño),
    usa un test de permutación Monte Carlo con `n_permutaciones` shuffles
    de la secuencia (preservando el conteo marginal, rompiendo solo el
    orden temporal).
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    n_ef = len(numeros_observados)
    idx = {v: i for i, v in enumerate(numeros_observados)}

    if len(secuencia) < 2:
        return {"loteria": loteria, "test_usado": "insuficientes_datos",
                "p_valor": np.nan, "significativo": False}

    origenes = secuencia[:-1]
    destinos = secuencia[1:]

    tabla = np.zeros((n_ef, n_ef), dtype=int)
    for o, d in zip(origenes, destinos):
        tabla[idx[o], idx[d]] += 1

    fila_sum = tabla.sum(axis=1, keepdims=True)
    col_sum = tabla.sum(axis=0, keepdims=True)
    total = tabla.sum()
    esperado = fila_sum @ col_sum / total if total else np.zeros_like(tabla, dtype=float)

    celdas_bajas = (esperado[fila_sum.ravel() > 0] < 5).mean() > 0.2 if total else True
    usar_montecarlo = grupo == "C" or celdas_bajas

    if not usar_montecarlo:
        chi2_stat, pval, _, _ = stats.chi2_contingency(tabla + 1e-9)
        return {
            "loteria": loteria, "test_usado": "chi2_contingency",
            "estadistico": float(chi2_stat), "p_valor": float(pval),
            "n_permutaciones": None,
            "significativo": pval < ALPHA_SIGNIFICANCIA,
        }

    rng = np.random.default_rng(SEED)
    with np.errstate(divide="ignore", invalid="ignore"):
        stat_obs = np.nansum(np.where(esperado > 0, (tabla - esperado) ** 2 / esperado, 0))

    origenes_idx = np.array([idx[o] for o in origenes])
    destinos_idx = np.array([idx[d] for d in destinos])
    fila_sum_flat = fila_sum.ravel()
    col_sum_flat = col_sum.ravel()

    stats_perm = np.empty(n_permutaciones)
    destinos_perm = destinos_idx.copy()
    for i in range(n_permutaciones):
        rng.shuffle(destinos_perm)
        flat_idx = origenes_idx * n_ef + destinos_perm
        tabla_p = np.bincount(flat_idx, minlength=n_ef * n_ef).reshape(n_ef, n_ef)
        col_p = tabla_p.sum(axis=0)
        esp_p = np.outer(fila_sum_flat, col_p) / total
        with np.errstate(divide="ignore", invalid="ignore"):
            stats_perm[i] = np.nansum(np.where(esp_p > 0, (tabla_p - esp_p) ** 2 / esp_p, 0))

    pval = float((np.sum(stats_perm >= stat_obs) + 1) / (n_permutaciones + 1))
    return {
        "loteria": loteria, "test_usado": "monte_carlo_permutacion",
        "estadistico": float(stat_obs), "p_valor": pval,
        "n_permutaciones": n_permutaciones,
        "significativo": pval < ALPHA_SIGNIFICANCIA,
    }


def runs_test(loteria: str, df: pd.DataFrame, orden_ascendente: bool) -> dict:
    """
    3.3 — Wald-Wolfowitz runs test sobre la secuencia aplanada.

    Decisión de mediana (documentada explícitamente, ver regla B del
    encargo): la mediana se calcula sobre los valores tratando 99->0
    (`valor_para_estadistico_numerico`), porque usar la mediana cruda
    distorsionaría el punto de corte al arrastrar el 99 hacia arriba.
    Esto solo afecta el corte por encima/por debajo de la mediana para
    definir "runs"; el conteo de runs en sí sigue usando los valores
    reales de la secuencia (el 99 se compara contra el corte, no se
    excluye de la secuencia).
    """
    secuencia = _secuencia_cronologica(df, orden_ascendente)
    if len(secuencia) < 2:
        return {"loteria": loteria, "p_valor": np.nan, "significativo": False}

    valores_ajustados = np.array([valor_para_estadistico_numerico(v) for v in secuencia])
    mediana = np.median(valores_ajustados)

    signos = valores_ajustados > mediana
    n1 = int(signos.sum())
    n2 = int((~signos).sum())
    n = n1 + n2
    n_runs = 1 + int(np.sum(signos[1:] != signos[:-1]))

    if n1 == 0 or n2 == 0:
        return {"loteria": loteria, "n_runs": n_runs, "p_valor": np.nan,
                "significativo": False,
                "nota": "No hay variación por encima/debajo de la mediana."}

    mu = 2 * n1 * n2 / n + 1
    var = (2 * n1 * n2 * (2 * n1 * n2 - n)) / (n**2 * (n - 1))
    if var <= 0:
        return {"loteria": loteria, "n_runs": n_runs, "p_valor": np.nan,
                "significativo": False}
    z = (n_runs - mu) / np.sqrt(var)
    pval = 2 * (1 - stats.norm.cdf(abs(z)))

    return {
        "loteria": loteria,
        "n_runs": n_runs,
        "n1_sobre_mediana": n1,
        "n2_bajo_mediana": n2,
        "mediana_usada": float(mediana),
        "z_estadistico": float(z),
        "p_valor": float(pval),
        "significativo": pval < ALPHA_SIGNIFICANCIA,
        "nota_mediana": (
            "Mediana calculada tratando Ballena(99) como 0 para evitar "
            "distorsión del punto de corte (regla B del encargo)."
        ),
    }


def calientes_frios(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    grupo: str,
) -> pd.DataFrame:
    """
    3.4 — Test binomial exacto por número (caliente/frío) con corrección
    de comparaciones múltiples:
    - Bonferroni para Grupo A/B (N_efectivo ~ 38, pocas comparaciones).
    - Benjamini-Hochberg (FDR) para Grupo C (72+ valores).
    """
    valores = df.values.ravel()
    valores = valores[~pd.isna(valores)].astype(int)
    n = len(valores)
    p0 = 1 / n_efectivo

    conteos = pd.Series(valores).value_counts().reindex(numeros_observados, fill_value=0)

    filas = []
    for numero, k in conteos.items():
        k = int(k)
        res = stats.binomtest(k, n, p0, alternative="two-sided")
        filas.append({
            "loteria": loteria,
            "numero": int(numero),
            "animal": nombre_semantico(numero, loteria),
            "apariciones": k,
            "freq_obs": k / n if n else np.nan,
            "freq_esp": p0,
            "p_valor": res.pvalue,
            "estado": "caliente" if k / n > p0 else "frío",
        })

    out = pd.DataFrame(filas)
    metodo = "fdr_bh" if grupo == "C" else "bonferroni"
    reject, pvals_corr, _, _ = multipletests(out["p_valor"], alpha=ALPHA_SIGNIFICANCIA, method=metodo)
    out["metodo_correccion"] = metodo
    out["p_valor_corregido"] = pvals_corr
    out["significativo"] = reject

    def _etiqueta(row):
        if not row["significativo"]:
            return None
        return (
            f"El número {row['numero']} ({row['animal']}) está "
            f"significativamente {row['estado']} en {loteria} "
            f"(freq observada {row['freq_obs']:.3f} vs esperada "
            f"{row['freq_esp']:.3f}, p={row['p_valor_corregido']:.3g})."
        )

    out["etiqueta_reporte"] = out.apply(_etiqueta, axis=1)
    return out.sort_values("p_valor_corregido").reset_index(drop=True)
