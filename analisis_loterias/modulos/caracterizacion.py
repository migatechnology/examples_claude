"""
Módulo 1 — Caracterización.

Construye una tabla resumen (una fila por lotería) que sirve de input a
todos los módulos siguientes. Ningún otro módulo debe re-derivar estos
metadatos de forma independiente.

⚠️ Hallazgo empírico importante (validado contra el pickle real de
`matrices_loterias`, no solo contra la especificación del encargo):

- El orden de las filas es en realidad **ascendente** por fecha (fila 0 =
  fecha más antigua, última fila = fecha más reciente), contrario a lo que
  decía el contrato original ("fila 0 = día más reciente"). Este módulo NO
  asume un orden fijo: parsea el índice de fechas y detecta la dirección
  cronológica real por lotería (`orden_ascendente`). Todos los módulos
  posteriores deben usar `fila_mas_reciente_es_ultima` (u ordenar
  explícitamente por fecha) en vez de asumir la fila 0.
- `lottoreal` no tiene Delfín (0 apariciones de 0) aunque sí tiene Ballena
  (466 veces el 99): su rango real es {1..36, 99}. `descubrir_rango` ya
  contempla esto correctamente porque se basa en valores observados, no en
  el grupo estadístico.

Política de NaN: esta caracterización solo cuenta y reporta NaN
(`nulls_pct`); nunca imputa.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from config import (
    DIAS_INACTIVIDAD_UMBRAL,
    GRUPO_A,
    GRUPO_B,
    GRUPO_C,
    MARKOV_OBS_MIN_GRANULAR_LAPLACE,
)
from modulos.codificacion import cross_validar_codificacion, descubrir_rango
from modulos.util_horarios import detectar_formato_original, horarios_normalizados


def _grupo_de(loteria: str) -> str:
    if loteria in GRUPO_A:
        return "A"
    if loteria in GRUPO_B:
        return "B"
    if loteria in GRUPO_C:
        return "C"
    return "desconocido"


def _fechas_parseadas(df: pd.DataFrame) -> pd.Series:
    """Parsea el índice de fechas (strings 'YYYY-MM-DD') a datetime."""
    return pd.to_datetime(pd.Series(df.index), errors="coerce")


def _detectar_orden_ascendente(fechas: pd.Series) -> bool:
    """
    True si la fila 0 es la fecha más antigua (orden ascendente).
    Se compara la primera fecha válida contra la última fecha válida.
    """
    validas = fechas.dropna()
    if len(validas) < 2:
        return True
    return validas.iloc[0] <= validas.iloc[-1]


def _obs_por_celda_markov(sorteos_validos: int, n_efectivo: int) -> float:
    """
    Observaciones esperadas por celda de una matriz de transición de orden 1
    (N_efectivo x N_efectivo), usada para decidir viabilidad granular.
    """
    if n_efectivo == 0:
        return 0.0
    return sorteos_validos / (n_efectivo ** 2)


def caracterizar(matrices_loterias: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Retorna un DataFrame con una fila por lotería. Ver docstring del módulo
    para las columnas. Imprime una tabla resumida al finalizar.
    """
    filas = []
    hoy = pd.Timestamp(datetime.now().date())

    for loteria, df in matrices_loterias.items():
        warnings: list[str] = []

        n_filas, m_cols = df.shape

        formato_original = detectar_formato_original(df.columns)
        try:
            horarios = horarios_normalizados(df)
        except ValueError as e:
            warnings.append(f"Error parseando horarios: {e}")
            horarios = []

        fechas = _fechas_parseadas(df)
        orden_ascendente = _detectar_orden_ascendente(fechas)
        fechas_validas = fechas.dropna()
        ultima_fecha = fechas_validas.max() if not fechas_validas.empty else pd.NaT
        dias_historico = (
            int((fechas_validas.max() - fechas_validas.min()).days)
            if len(fechas_validas) >= 2
            else 0
        )
        dias_desde_ultima_fecha = (
            int((hoy - ultima_fecha).days) if pd.notna(ultima_fecha) else None
        )
        activa = (
            dias_desde_ultima_fecha is not None
            and dias_desde_ultima_fecha <= DIAS_INACTIVIDAD_UMBRAL
        )
        if not activa:
            warnings.append(
                f"Lotería inactiva: {dias_desde_ultima_fecha} días desde el "
                "último sorteo (> umbral de "
                f"{DIAS_INACTIVIDAD_UMBRAL}). Excluida de inter-lotería y "
                "del vector N+1 vivo."
            )

        sorteos_totales_validos = int(df.notna().sum().sum())
        nulls_pct = float(df.isna().sum().sum() / df.size * 100)

        rango = descubrir_rango(df, loteria)
        cross_val = cross_validar_codificacion(df, loteria)
        warnings.extend(cross_val["warnings"])

        grupo = _grupo_de(loteria)

        obs_celda = _obs_por_celda_markov(sorteos_totales_validos, rango["N_efectivo"])
        markov_granular_viable = obs_celda >= MARKOV_OBS_MIN_GRANULAR_LAPLACE
        if not markov_granular_viable:
            warnings.append(
                f"obs/celda Markov = {obs_celda:.2f} < "
                f"{MARKOV_OBS_MIN_GRANULAR_LAPLACE}: se omite Markov "
                "granular, solo Markov agrupado (Caliente/Neutro/Frío)."
            )

        filas.append({
            "loteria": loteria,
            "filas": n_filas,
            "columnas": m_cols,
            "horarios": horarios,
            "horario_formato_original": formato_original,
            "sorteos_totales_validos": sorteos_totales_validos,
            "dias_historico": dias_historico,
            "orden_ascendente": orden_ascendente,
            "numeros_observados": rango["numeros_observados"],
            "N_efectivo": rango["N_efectivo"],
            "min_num": rango["min_num"],
            "max_num": rango["max_num"],
            "max_num_real": rango["max_num_real"],
            "tiene_ballena": rango["tiene_ballena"],
            "tiene_delfin": rango["tiene_delfin"],
            "huecos_reales": rango["huecos_reales"],
            "obs_por_celda_markov_orden1": obs_celda,
            "grupo": grupo,
            "markov_granular_viable": markov_granular_viable,
            "markov_agrupado_viable": True,
            "inter_loteria_viable": activa,
            "ultima_fecha": ultima_fecha,
            "dias_desde_ultima_fecha": dias_desde_ultima_fecha,
            "activa": activa,
            "nulls_pct": nulls_pct,
            "n_ceros_delfin": cross_val["n_ceros_delfin"],
            "n_99_ballena": cross_val["n_99_ballena"],
            "warnings": warnings,
        })

    tabla = pd.DataFrame(filas).set_index("loteria", drop=False).reset_index(drop=True)
    _imprimir_resumen(tabla)
    return tabla


def _imprimir_resumen(tabla: pd.DataFrame) -> None:
    cols_resumen = [
        "loteria", "filas", "columnas", "grupo", "N_efectivo",
        "tiene_ballena", "tiene_delfin", "activa",
        "dias_desde_ultima_fecha", "obs_por_celda_markov_orden1",
        "markov_granular_viable", "nulls_pct",
    ]
    resumen = tabla[cols_resumen].copy()
    resumen["nulls_pct"] = resumen["nulls_pct"].round(2)
    resumen["obs_por_celda_markov_orden1"] = resumen[
        "obs_por_celda_markov_orden1"
    ].round(2)
    print("=" * 100)
    print("MÓDULO 1 — CARACTERIZACIÓN DE LOTERÍAS")
    print("=" * 100)
    with pd.option_context("display.max_columns", None, "display.width", 160):
        print(resumen.to_string(index=False))
    print("=" * 100)
    n_warn = tabla["warnings"].apply(len).sum()
    if n_warn:
        print(f"Total de warnings emitidos: {n_warn} (ver columna 'warnings')")
