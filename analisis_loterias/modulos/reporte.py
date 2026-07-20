"""
Módulo 8 — Confianza y disclaimers.

Genera un semáforo de confianza por lotería (a partir de la evidencia
reunida en los módulos 1-7) y arma `reporte_honestidad.md`, traduciendo
siempre el código numérico a nombre semántico del animal.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd


def semaforo_confianza(
    loteria: str,
    fila_caracterizacion: pd.Series,
    chi2_result: dict,
    markov_test: dict | None,
    score_madurez_result: dict,
    hot_compartidos_df: pd.DataFrame,
) -> dict:
    """
    Semáforo simple basado en cuántas fuentes de evidencia independientes
    apuntan en la misma dirección para esta lotería. No es una garantía de
    predictibilidad real — ver disclaimers en reporte_honestidad.md.
    """
    señales = 0
    detalles = []

    if fila_caracterizacion["nulls_pct"] > 15:
        detalles.append(f"Alto % de NaN ({fila_caracterizacion['nulls_pct']:.1f}%): reduce confianza.")

    if chi2_result.get("significativo"):
        señales += 1
        detalles.append("Chi² global significativo (Módulo 3.1): distribución no uniforme.")

    if markov_test and markov_test.get("significativo"):
        señales += 1
        detalles.append("Matriz de transición significativamente distinta de uniforme (Módulo 4.2).")

    if score_madurez_result.get("hay_evidencia_estadistica"):
        señales += 1
        detalles.append("Enjaulamiento con evidencia estadística (Módulo 5.1).")

    if not hot_compartidos_df.empty:
        señales += 1
        detalles.append(f"{len(hot_compartidos_df)} número(s) caliente(s) compartido(s) (Módulo 6.3).")

    if not fila_caracterizacion["activa"]:
        color = "gris"
        detalles.insert(0, "Lotería inactiva: excluida del vector N+1 vivo.")
    elif señales >= 3:
        color = "verde"
    elif señales >= 1:
        color = "amarillo"
    else:
        color = "rojo"

    return {
        "loteria": loteria,
        "color": color,
        "señales_de_evidencia": señales,
        "detalles": detalles,
    }


def generar_reporte_honestidad(
    tabla_caracterizacion: pd.DataFrame,
    semaforos: list[dict],
    hallazgos_calientes_frios: dict[str, pd.DataFrame],
    hot_compartidos_df: pd.DataFrame,
    scores_madurez: dict[str, dict],
    output_path: str,
) -> None:
    """
    Escribe `reporte_honestidad.md`. Cada hallazgo cuantitativo incluye el
    nombre semántico del animal junto al código numérico, tal como exige
    el encargo (regla D del Módulo 0A).
    """
    lineas = []
    lineas.append("# Reporte de honestidad estadística\n")
    lineas.append(f"Generado: {datetime.now().isoformat(timespec='seconds')}\n")
    lineas.append(
        "\n> ⚠️ **Nota de codificación**: en todas las matrices (excepto "
        "`granjamillonaria`), el número **99 representa al animal Ballena** "
        "(el tradicional '00' de la tabla de animalitos, re-codificado para "
        "distinguirlo del Delfín = 0). El 99 **no es un outlier**: es una "
        "categoría más entre los N_efectivo valores observados. Todos los "
        "hallazgos de este reporte usan el nombre semántico del animal.\n"
    )

    lineas.append("\n## Disclaimer general\n")
    lineas.append(
        "Este análisis busca patrones estadísticos en datos históricos de "
        "sorteos de animalitos. Ningún hallazgo aquí implica que el sistema "
        "de generación sea predecible ni manipulable. Los p-valores "
        "significativos en series largas (miles de sorteos, decenas de "
        "categorías) pueden aparecer por múltiples comparaciones incluso "
        "bajo H0 verdadera; se aplicó corrección (Bonferroni/FDR) donde "
        "correspondía, pero el usuario debe interpretar todo con cautela. "
        "El score de madurez y las propuestas del Módulo 7 son "
        "**descriptivos**, no garantías.\n"
    )

    lineas.append("\n## Semáforo de confianza por lotería\n")
    lineas.append("| Lotería | Color | Señales de evidencia | Detalle |")
    lineas.append("|---|---|---|---|")
    for s in semaforos:
        detalle = "; ".join(s["detalles"]) if s["detalles"] else "Sin señales relevantes."
        lineas.append(f"| {s['loteria']} | {s['color']} | {s['señales_de_evidencia']} | {detalle} |")

    lineas.append("\n## Números calientes/fríos significativos por lotería\n")
    for loteria, df_cf in hallazgos_calientes_frios.items():
        sig = df_cf[df_cf["significativo"]]
        if sig.empty:
            continue
        lineas.append(f"\n### {loteria}\n")
        for etiqueta in sig["etiqueta_reporte"].dropna():
            lineas.append(f"- {etiqueta}")

    lineas.append("\n## Hot compartidos entre loterías (Módulo 6.3)\n")
    if hot_compartidos_df.empty:
        lineas.append("No se encontraron números calientes compartidos por al menos "
                       "K loterías del mismo grupo en esta corrida.\n")
    else:
        for etiqueta in hot_compartidos_df["etiqueta_reporte"]:
            lineas.append(f"- {etiqueta}")

    lineas.append("\n## Falacia del jugador / madurez (Módulo 5.2)\n")
    for loteria, sm in scores_madurez.items():
        lineas.append(f"\n### {loteria}\n")
        lineas.append(f"{sm['mensaje']}\n")
        top = sm["ranking"].head(3)
        for _, row in top.iterrows():
            lineas.append(
                f"- Número {row['numero']} ({row['animal']}): score de "
                f"madurez (GAP normalizado) = {row['score_madurez']:.2f}"
            )

    lineas.append("\n## Cross-validación de codificación (Módulo 0A.F)\n")
    lineas.append("| Lotería | Ceros (Delfín) | 99 (Ballena) | Tiene Ballena |")
    lineas.append("|---|---|---|---|")
    for _, row in tabla_caracterizacion.iterrows():
        lineas.append(
            f"| {row['loteria']} | {row['n_ceros_delfin']} | "
            f"{row['n_99_ballena']} | {row['tiene_ballena']} |"
        )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
