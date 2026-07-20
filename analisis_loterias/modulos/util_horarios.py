"""
Módulo 0B — Utilidades de horario.

Normaliza los distintos formatos de columnas observados empíricamente:
- 12h estándar: "08:00 AM", "01:00 PM"
- 24h: "08:00", "13:00"  (lottoreal)
- 12h con minutos no redondos: "08:05 AM", "09:05 AM" (monjemillonario),
  "08:10 AM", "09:10 AM" (la-ricachona)

Nunca se usa parsing por regex frágil: se delega en
`datetime.datetime.strptime` probando los formatos conocidos en orden.
"""

from __future__ import annotations

from datetime import datetime, time

import pandas as pd

_FORMATOS_CONOCIDOS = (
    "%I:%M %p",  # 12h: "08:00 AM", "08:05 AM", "01:00 PM"
    "%H:%M",     # 24h: "08:00", "13:00"
)


def parsear_horario(col_name: str) -> time:
    """
    Normaliza cualquier string de columna a `datetime.time`.

    Acepta "08:00 AM", "08:00", "13:00", "08:05 AM", etc. Prueba cada
    formato conocido y usa el primero que parsee sin error.
    """
    texto = str(col_name).strip()
    ultimo_error = None
    for fmt in _FORMATOS_CONOCIDOS:
        try:
            return datetime.strptime(texto, fmt).time()
        except ValueError as e:
            ultimo_error = e
            continue
    raise ValueError(
        f"No se pudo parsear el horario '{col_name}' con los formatos "
        f"conocidos {_FORMATOS_CONOCIDOS}: {ultimo_error}"
    )


def detectar_formato_original(columnas) -> str:
    """Retorna '12h' o '24h' según si alguna columna trae AM/PM."""
    for c in columnas:
        texto = str(c).strip().upper()
        if "AM" in texto or "PM" in texto:
            return "12h"
    return "24h"


def normalizar_horarios_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Retorna una copia de `df` con las columnas renombradas a "HH:MM" en
    formato 24h, preservando el orden original de columnas.
    """
    nuevas_cols = {}
    for c in df.columns:
        t = parsear_horario(c)
        nuevas_cols[c] = t.strftime("%H:%M")
    return df.rename(columns=nuevas_cols)


def horarios_normalizados(df: pd.DataFrame) -> list[time]:
    """Lista de `datetime.time` normalizados, en el orden de las columnas."""
    return [parsear_horario(c) for c in df.columns]
