"""
Orquestador del análisis de loterías de animalitos.

Uso:
    python main.py /ruta/a/matrices_loterias.pkl

Asume que `matrices_loterias` (dict[str, pd.DataFrame]) ya fue construido
por un script previo y viene serializado en un pickle. Este script NO
construye matrices ni se conecta a ninguna base de datos — solo las
deserializa y ejecuta el pipeline de análisis (Módulos 0-9).
"""

from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import config
from modulos.caracterizacion import caracterizar
from modulos.descriptivo import frecuencias_globales, frecuencias_por_columna, gap_por_numero
from modulos.inferencial import chi2_global, independencia_consecutivos, runs_test, calientes_frios
from modulos.markov import vector_distribucion_siguiente
from modulos.enjaulamiento import test_empirico_gap, score_madurez
from modulos.inter_loteria import coincidencias_por_dia, test_dependencia_pares, hot_compartidos
from modulos.ensemble import vector_propuestas_loteria
from modulos.reporte import semaforo_confianza, generar_reporte_honestidad
from modulos.backtesting import ejecutar_backtesting


def main(matrices_loterias: dict[str, pd.DataFrame],
         output_dir: str = config.OUTPUT_DIR,
         dias_backtesting: int = config.DIAS_BACKTESTING_DEFAULT) -> dict:
    np.random.seed(config.SEED)

    out_dir = Path(output_dir)
    (out_dir / "figuras").mkdir(parents=True, exist_ok=True)

    # Módulo 1
    tabla = caracterizar(matrices_loterias)
    tabla_idx = tabla.set_index("loteria", drop=False)

    # Módulo 2 + 3 + 4 + 5, por lotería
    frecs_globales, frecs_columna, gaps, chi2_res, calientes, markov_dist, tests_empiricos, scores_mad = (
        {}, {}, {}, {}, {}, {}, {}, {}
    )
    for loteria, row in tabla_idx.iterrows():
        df = matrices_loterias[loteria]
        frecs_globales[loteria] = frecuencias_globales(loteria, df, row["N_efectivo"])
        frecs_columna[loteria] = frecuencias_por_columna(loteria, df, row["N_efectivo"])
        gaps[loteria] = gap_por_numero(loteria, df, row["numeros_observados"], row["N_efectivo"], row["orden_ascendente"])
        chi2_res[loteria] = chi2_global(loteria, df, row["numeros_observados"])
        calientes[loteria] = calientes_frios(loteria, df, row["numeros_observados"], row["N_efectivo"], row["grupo"])
        markov_dist[loteria] = vector_distribucion_siguiente(
            loteria, df, row["numeros_observados"], row["orden_ascendente"], row["obs_por_celda_markov_orden1"]
        )
        te = test_empirico_gap(loteria, df, row["numeros_observados"], row["N_efectivo"], row["orden_ascendente"])
        tests_empiricos[loteria] = te
        scores_mad[loteria] = score_madurez(loteria, gaps[loteria], te)

    # Módulo 6 — inter-lotería (solo activas)
    coincidencias = coincidencias_por_dia(matrices_loterias, tabla)
    dependencia_pares = test_dependencia_pares(matrices_loterias, tabla)
    hot_compartidos_df = hot_compartidos(calientes, tabla)
    numeros_hot_por_loteria = {}
    for loteria in tabla_idx.index:
        nums = set(hot_compartidos_df.loc[
            hot_compartidos_df["loterias"].apply(lambda l: loteria in l), "numero"
        ]) if not hot_compartidos_df.empty else set()
        numeros_hot_por_loteria[loteria] = nums

    # Módulo 7 — ensemble / vector de propuestas (solo loterías activas)
    propuestas = []
    for loteria, row in tabla_idx[tabla_idx["activa"]].iterrows():
        df = matrices_loterias[loteria]
        dist_markov = markov_dist[loteria].get("distribucion") or {
            v: 1 / row["N_efectivo"] for v in row["numeros_observados"]
        }
        markov_sig = bool(
            (markov_dist[loteria].get("test_vs_uniforme") or {}).get("significativo", False)
        )
        enjaulamiento_evidencia = scores_mad[loteria]["hay_evidencia_estadistica"]
        vp = vector_propuestas_loteria(
            loteria, df, row["numeros_observados"], row["N_efectivo"], row["columnas"],
            dist_markov, gaps[loteria], frecs_columna[loteria],
            numeros_hot_por_loteria[loteria], markov_sig, enjaulamiento_evidencia,
        )
        propuestas.append(vp)
    vector_propuestas = pd.concat(propuestas, ignore_index=True) if propuestas else pd.DataFrame()

    # Módulo 8 — semáforo + reporte de honestidad
    semaforos = []
    for loteria, row in tabla_idx.iterrows():
        s = semaforo_confianza(
            loteria, row, chi2_res[loteria],
            markov_dist[loteria].get("test_vs_uniforme"),
            scores_mad[loteria], hot_compartidos_df[
                hot_compartidos_df["loterias"].apply(lambda l, lo=loteria: lo in l)
            ] if not hot_compartidos_df.empty else hot_compartidos_df,
        )
        semaforos.append(s)

    generar_reporte_honestidad(
        tabla, semaforos, calientes, hot_compartidos_df, scores_mad,
        str(out_dir / "reporte_honestidad.md"),
    )

    # Excel — vector de propuestas
    vector_propuestas_export = vector_propuestas.copy()
    for col in ("top_3_animales", "componentes_activos"):
        if col in vector_propuestas_export.columns:
            vector_propuestas_export[col] = vector_propuestas_export[col].apply(
                lambda l: "; ".join(l) if isinstance(l, list) else l
            )
    vector_propuestas_export.to_excel(out_dir / "vector_propuestas.xlsx", index=False)

    # Módulo 9 — backtesting
    predicciones = ejecutar_backtesting(matrices_loterias, tabla, dias_backtesting,
                                         str(out_dir / "predicciones.csv"))

    print(f"\nListo. Salidas en: {out_dir.resolve()}")

    return {
        "tabla_caracterizacion": tabla,
        "frecuencias_globales": frecs_globales,
        "frecuencias_por_columna": frecs_columna,
        "gaps": gaps,
        "chi2_global": chi2_res,
        "calientes_frios": calientes,
        "markov": markov_dist,
        "tests_empiricos_gap": tests_empiricos,
        "scores_madurez": scores_mad,
        "coincidencias_inter_loteria": coincidencias,
        "dependencia_pares": dependencia_pares,
        "hot_compartidos": hot_compartidos_df,
        "vector_propuestas": vector_propuestas,
        "semaforos": semaforos,
        "predicciones_backtesting": predicciones,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python main.py /ruta/a/matrices_loterias.pkl [output_dir] [dias_backtesting]")
        sys.exit(1)

    pkl_path = sys.argv[1]
    out_dir_arg = sys.argv[2] if len(sys.argv) > 2 else config.OUTPUT_DIR
    dias_bt_arg = int(sys.argv[3]) if len(sys.argv) > 3 else config.DIAS_BACKTESTING_DEFAULT

    with open(pkl_path, "rb") as f:
        matrices_loterias = pickle.load(f)

    main(matrices_loterias, out_dir_arg, dias_bt_arg)
