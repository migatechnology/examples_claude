"""
Módulo 7 — Vector 1×m de propuestas por lotería (ensemble adaptativo).

7.1 Pesos adaptativos: arrancan en un baseline uniforme entre los
    componentes disponibles y reciben bonos si el componente respectivo
    tiene evidencia estadística (Markov significativo, enjaulamiento con
    evidencia, chi² de columna significativo, hot compartidos).
7.2 Distribución final = promedio ponderado de las distribuciones de cada
    componente (Markov, Horario, GAP, Inter-lotería, baseline uniforme).
7.3 Salida con nombre semántico del animal.

Componentes:
- A (Markov): distribución de `markov.vector_distribucion_siguiente`.
- B (Horario): distribución empírica del horario específico del sorteo,
  normalizada.
- C (GAP): distribución proporcional a `gap_normalizado` (a mayor GAP
  relativo, mayor peso — descriptivo, no causal, ver Módulo 5).
- D (Inter): boost proporcional sobre los números marcados como "hot
  compartidos" (Módulo 6.3) que aplican a esta lotería.
- E (baseline): uniforme 1/N_efectivo, siempre presente como piso.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from modulos.codificacion import nombre_semantico

PESO_BASE = {"markov": 0.30, "horario": 0.20, "gap": 0.20, "inter": 0.10, "uniforme": 0.20}
BONO_MARKOV = 0.15
BONO_GAP = 0.15
BONO_HORARIO = 0.10
BONO_INTER = 0.10


def _normalizar(d: dict[int, float]) -> dict[int, float]:
    total = sum(d.values())
    if total <= 0:
        n = len(d)
        return {k: 1 / n for k in d}
    return {k: v / total for k, v in d.items()}


def calcular_pesos_adaptativos(
    markov_test_significativo: bool,
    enjaulamiento_evidencia: bool,
    chi2_columna_significativo: bool,
    hot_compartido_presente: bool,
) -> dict[str, float]:
    """7.1 — Pesos base + bonos, luego renormalizados a suma 1."""
    pesos = dict(PESO_BASE)
    if markov_test_significativo:
        pesos["markov"] += BONO_MARKOV
    if enjaulamiento_evidencia:
        pesos["gap"] += BONO_GAP
    if chi2_columna_significativo:
        pesos["horario"] += BONO_HORARIO
    if hot_compartido_presente:
        pesos["inter"] += BONO_INTER
    total = sum(pesos.values())
    return {k: v / total for k, v in pesos.items()}


def _distribucion_horario(
    df: pd.DataFrame, horario_col: str, numeros_observados: list[int]
) -> dict[int, float]:
    if horario_col not in df.columns:
        n = len(numeros_observados)
        return {v: 1 / n for v in numeros_observados}
    serie = df[horario_col].dropna().astype(int)
    conteos = serie.value_counts().reindex(numeros_observados, fill_value=0)
    if conteos.sum() == 0:
        n = len(numeros_observados)
        return {v: 1 / n for v in numeros_observados}
    # Suavizado Laplace leve para no anular componentes con 0 apariciones.
    return _normalizar((conteos + 1).to_dict())


def _distribucion_gap(gap_df: pd.DataFrame, numeros_observados: list[int]) -> dict[int, float]:
    serie = gap_df.set_index("numero")["gap_normalizado"].reindex(numeros_observados)
    serie = serie.fillna(serie.median() if serie.notna().any() else 1.0).clip(lower=0.01)
    return _normalizar(serie.to_dict())


def _distribucion_inter(
    numeros_observados: list[int], numeros_hot_compartidos: set[int]
) -> dict[int, float]:
    base = {v: (2.0 if v in numeros_hot_compartidos else 1.0) for v in numeros_observados}
    return _normalizar(base)


def vector_propuestas_loteria(
    loteria: str,
    df: pd.DataFrame,
    numeros_observados: list[int],
    n_efectivo: int,
    m_columnas: int,
    distribucion_markov: dict[int, float],
    gap_df: pd.DataFrame,
    frecuencias_columna_df: pd.DataFrame,
    numeros_hot_compartidos: set[int],
    markov_test_significativo: bool,
    enjaulamiento_evidencia: bool,
) -> pd.DataFrame:
    """
    7.2/7.3 — Construye el vector 1×m de propuestas (una fila por sorteo
    del día, m = df.shape[1]).

    `distribucion_markov`: dict numero->prob (misma para todos los
    horarios del día, ya que el estado actual de Markov no cambia dentro
    del día — se recalcularía sorteo a sorteo en un uso incremental real).
    """
    uniforme = {v: 1 / n_efectivo for v in numeros_observados}
    dist_gap = _distribucion_gap(gap_df, numeros_observados)
    dist_inter = _distribucion_inter(numeros_observados, numeros_hot_compartidos)

    filas = []
    for idx_col, horario in enumerate(df.columns):
        chi2_col_sig = False
        if not frecuencias_columna_df.empty:
            sub = frecuencias_columna_df[frecuencias_columna_df["horario"] == horario]
            chi2_col_sig = bool(sub["significativo_bonferroni"].any()) if not sub.empty else False

        hot_presente = len(numeros_hot_compartidos) > 0
        pesos = calcular_pesos_adaptativos(
            markov_test_significativo, enjaulamiento_evidencia, chi2_col_sig, hot_presente
        )

        dist_horario = _distribucion_horario(df, horario, numeros_observados)

        dist_final = {}
        for v in numeros_observados:
            dist_final[v] = (
                pesos["markov"] * distribucion_markov.get(v, uniforme[v])
                + pesos["horario"] * dist_horario.get(v, uniforme[v])
                + pesos["gap"] * dist_gap.get(v, uniforme[v])
                + pesos["inter"] * dist_inter.get(v, uniforme[v])
                + pesos["uniforme"] * uniforme[v]
            )
        dist_final = _normalizar(dist_final)

        ranking = sorted(dist_final.items(), key=lambda kv: kv[1], reverse=True)
        num_propuesto, prob_estimada = ranking[0]
        top3 = ranking[:3]
        prob_uniforme = 1 / n_efectivo
        lift = prob_estimada / prob_uniforme if prob_uniforme else np.nan

        confianza = "baja"
        if lift >= 1.5:
            confianza = "media"
        if lift >= 2.0:
            confianza = "alta"

        componentes_activos = [k for k, v in pesos.items() if v > PESO_BASE.get(k, 0)]

        filas.append({
            "loteria": loteria,
            "sorteo_idx": idx_col,
            "horario": horario,
            "num_propuesto": num_propuesto,
            "animal_propuesto": nombre_semantico(num_propuesto, loteria),
            "prob_estimada": prob_estimada,
            "prob_uniforme": prob_uniforme,
            "lift": lift,
            "top_3_animales": [
                f"{n} ({nombre_semantico(n, loteria)}): {p:.3f}" for n, p in top3
            ],
            "componentes_activos": componentes_activos,
            "confianza": confianza,
        })

    return pd.DataFrame(filas)
