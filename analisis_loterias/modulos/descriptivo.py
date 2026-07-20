"""
Módulo 2 — Análisis descriptivo.

2.1 Frecuencias globales (incluyendo 99=Ballena como categoría más).
2.2 Frecuencias por columna/horario + chi² con corrección Bonferroni.
2.3 GAP por número (en sorteos, no en días).

Política de NaN: todas las frecuencias se calculan sobre celdas no-NaN
(`sorteos_totales_validos`); NaN nunca se imputa ni se cuenta como
aparición de ningún número.

Orden cronológico: estas funciones usan `orden_ascendente` (de
caracterizar()) para reconstruir la secuencia temporal correcta en vez de
asumir la fila 0 como más reciente o más antigua.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from modulos.codificacion import nombre_semantico


def _secuencia_cronologica(df: pd.DataFrame, orden_ascendente: bool) -> pd.DataFrame:
    """Retorna una copia de `df` ordenada ascendentemente en el tiempo."""
    return df if orden_ascendente else df.iloc[::-1].reset_index(drop=True)


def _wilson_ci(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Wilson score interval para una proporción binomial."""
    if n == 0:
        return (np.nan, np.nan)
    z = stats.norm.ppf(1 - alpha / 2)
    phat = k / n
    denom = 1 + z**2 / n
    centro = phat + z**2 / (2 * n)
    margen = z * np.sqrt(phat * (1 - phat) / n + z**2 / (4 * n**2))
    return ((centro - margen) / denom, (centro + margen) / denom)


def frecuencias_globales(loteria: str, df: pd.DataFrame, n_efectivo: int) -> pd.DataFrame:
    """
    2.1 — Frecuencias globales por número, con IC 95% Wilson.

    Retorna columnas: loteria, numero, animal, apariciones, freq_rel,
    freq_esp, ci_lower, ci_upper.
    """
    valores = df.values.ravel()
    valores = valores[~pd.isna(valores)].astype(int)
    total = len(valores)
    freq_esp = 1 / n_efectivo if n_efectivo else np.nan

    conteos = pd.Series(valores).value_counts()
    filas = []
    for numero, apariciones in conteos.items():
        ci_lo, ci_hi = _wilson_ci(int(apariciones), total)
        filas.append({
            "loteria": loteria,
            "numero": int(numero),
            "animal": nombre_semantico(numero, loteria),
            "apariciones": int(apariciones),
            "freq_rel": apariciones / total if total else np.nan,
            "freq_esp": freq_esp,
            "ci_lower": ci_lo,
            "ci_upper": ci_hi,
        })
    out = pd.DataFrame(filas).sort_values("numero").reset_index(drop=True)
    return out


def frecuencias_por_columna(loteria: str, df: pd.DataFrame, n_efectivo: int) -> pd.DataFrame:
    """
    2.2 — Frecuencia por valor dentro de cada columna (horario) + chi²
    de esa columna contra la distribución global de la lotería, con
    corrección Bonferroni por número de columnas (m).

    Retorna: loteria, horario, numero, animal, apariciones, freq_rel,
    chi2_col_pval, chi2_col_pval_bonferroni, significativo_bonferroni.
    """
    m = df.shape[1]
    global_counts = pd.Series(df.values.ravel()).dropna().astype(int).value_counts()
    global_total = int(global_counts.sum())
    global_freq = global_counts / global_total

    filas = []
    pvals_por_columna = {}
    for col in df.columns:
        serie = df[col].dropna().astype(int)
        n_col = len(serie)
        if n_col == 0:
            continue
        conteos_col = serie.value_counts()

        # Chi² de esta columna vs. distribución global (esperado = freq
        # global * n_col), alineando categorías por los valores observados
        # globalmente para no perder soporte estadístico.
        categorias = global_freq.index
        obs = conteos_col.reindex(categorias, fill_value=0).values
        esp = (global_freq.values * n_col)
        esp_valido = esp > 0
        if esp_valido.sum() >= 2 and n_col > 0:
            chi2, pval = stats.chisquare(obs[esp_valido], esp[esp_valido])
        else:
            chi2, pval = np.nan, np.nan
        pvals_por_columna[col] = pval

        for numero, apariciones in conteos_col.items():
            filas.append({
                "loteria": loteria,
                "horario": col,
                "numero": int(numero),
                "animal": nombre_semantico(numero, loteria),
                "apariciones": int(apariciones),
                "freq_rel": apariciones / n_col,
                "chi2_col_pval": pval,
            })

    out = pd.DataFrame(filas)
    if out.empty:
        return out
    out["chi2_col_pval_bonferroni"] = (out["chi2_col_pval"] * m).clip(upper=1.0)
    out["significativo_bonferroni"] = out["chi2_col_pval_bonferroni"] < 0.05
    return out.sort_values(["horario", "numero"]).reset_index(drop=True)


def gap_por_numero(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    orden_ascendente: bool,
) -> pd.DataFrame:
    """
    2.3 — GAP (en sorteos, no en días) por número.

    - gap_actual: sorteos desde la última aparición hasta el sorteo más
      reciente (0 si salió en el último sorteo).
    - gap_promedio_historico, gap_maximo_historico: sobre la secuencia
      completa de gaps observados para ese número.
    - gap_esperado_teorico ≈ N_efectivo (esperanza de una geométrica con
      p=1/N_efectivo).
    - gap_normalizado = gap_actual / gap_promedio_historico.

    El 99 (Ballena) se calcula exactamente igual que cualquier otro valor;
    no recibe tratamiento especial en este módulo.
    """
    df_cron = _secuencia_cronologica(df, orden_ascendente)
    secuencia = df_cron.values.ravel()
    # NaN se descarta de la secuencia de "sorteos" (no cuenta como sorteo
    # sin resultado para efectos de GAP, ya que no sabemos qué animal salió).
    secuencia = secuencia[~pd.isna(secuencia)].astype(int)
    n_sorteos = len(secuencia)

    filas = []
    for numero in numeros_observados:
        posiciones = np.where(secuencia == numero)[0]
        if len(posiciones) == 0:
            gap_actual = n_sorteos
            gap_prom = np.nan
            gap_max = np.nan
        else:
            gap_actual = int(n_sorteos - 1 - posiciones[-1])
            if len(posiciones) > 1:
                gaps = np.diff(posiciones) - 1
                gap_prom = float(np.mean(gaps)) if len(gaps) else np.nan
                gap_max = int(np.max(gaps)) if len(gaps) else np.nan
            else:
                gap_prom = np.nan
                gap_max = np.nan

        gap_esp_teorico = n_efectivo - 1 if n_efectivo else np.nan
        gap_norm = (
            gap_actual / gap_prom if gap_prom and gap_prom > 0 else np.nan
        )

        filas.append({
            "loteria": loteria,
            "numero": numero,
            "animal": nombre_semantico(numero, loteria),
            "gap_actual": gap_actual,
            "gap_promedio_historico": gap_prom,
            "gap_maximo_historico": gap_max,
            "gap_esperado_teorico": gap_esp_teorico,
            "gap_normalizado": gap_norm,
        })

    return pd.DataFrame(filas).sort_values("gap_normalizado", ascending=False,
                                            na_position="last").reset_index(drop=True)
