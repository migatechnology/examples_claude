"""
Módulo 0A — Codificación.

Expone utilidades centrales para respetar la regla crítica:

    Ballena -> 99   (no es outlier, es un animal legítimo)
    Delfín  -> 0

y para traducir números a nombres semánticos de animal en todos los
reportes orientados a humanos.

Política de NaN: estas funciones nunca imputan. `pd.notna` se usa para
distinguir "no hubo sorteo" (NaN) de "salió Ballena" (99) o "salió Delfín" (0).
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from config import (
    BALLENA_CODIGO,
    DELFIN_CODIGO,
    LOTERIAS_SIN_BALLENA,
    MAPA_ANIMALES_BASE,
    MAPA_ANIMALES_EXTENDIDO_GRUPO_C,
)


def es_ballena(x) -> bool:
    """True si el valor representa Ballena (99). NaN -> False."""
    if pd.isna(x):
        return False
    return int(x) == BALLENA_CODIGO


def es_delfin(x) -> bool:
    """True si el valor representa Delfín (0). NaN -> False."""
    if pd.isna(x):
        return False
    return int(x) == DELFIN_CODIGO


def _mapa_completo(loteria: str) -> dict:
    """Mapa numero->animal efectivo para una lotería dada."""
    if loteria in LOTERIAS_SIN_BALLENA:
        # granjamillonaria: sin semántica de animal conocida; se deja vacío
        # a propósito (ver config.py). nombre_semantico hará fallback al
        # número como string.
        return {}
    mapa = dict(MAPA_ANIMALES_BASE)
    mapa.update(MAPA_ANIMALES_EXTENDIDO_GRUPO_C)
    return mapa


def nombre_semantico(numero, loteria: str) -> str:
    """
    Devuelve el nombre del animal para presentación al usuario.

    Ejemplos:
        nombre_semantico(99, "lottoactivo") -> "Ballena"
        nombre_semantico(0, "lottoactivo")  -> "Delfín"
        nombre_semantico(15, "lottoactivo") -> "Zorro"
        nombre_semantico(50, "guacharoactivo") -> "Animal_50 (sin verificar)"
        nombre_semantico(5, "granjamillonaria") -> "5" (sin mapa semántico)
    """
    if pd.isna(numero):
        return "NaN"
    numero = int(numero)
    mapa = _mapa_completo(loteria)
    if not mapa:
        return str(numero)
    if numero in mapa:
        return mapa[numero]
    return f"Animal_{numero} (sin verificar)"


def valores_permitidos(loteria: str, numeros_observados: Iterable[int]) -> list:
    """
    Retorna la lista de valores válidos observados para una lotería,
    respetando que granjamillonaria no tiene 99.

    No filtra nada extra: simplemente normaliza a int y ordena, ya que
    `numeros_observados` (obtenido de descubrir_rango) ya es la fuente de
    verdad sobre qué apareció realmente.
    """
    vistos = sorted({int(v) for v in numeros_observados if pd.notna(v)})
    if loteria in LOTERIAS_SIN_BALLENA and BALLENA_CODIGO in vistos:
        # No debería ocurrir según el contrato del script previo, pero se
        # documenta la salvaguarda en vez de fallar silenciosamente.
        raise ValueError(
            f"{loteria} está marcada como sin Ballena pero se observó el "
            f"código {BALLENA_CODIGO} en los datos. Revisar codificación."
        )
    return vistos


def es_valor_valido(valor, loteria: str) -> bool:
    """True si `valor` es un código legítimo para `loteria` (no NaN)."""
    if pd.isna(valor):
        return False
    valor = int(valor)
    if loteria in LOTERIAS_SIN_BALLENA:
        return valor != BALLENA_CODIGO
    return True


def descubrir_rango(df_loteria: pd.DataFrame, loteria: str) -> dict:
    """
    Auto-descubre el rango efectivo de valores de una lotería respetando la
    codificación 99=Ballena.

    Retorna dict con:
    - numeros_observados: sorted list de valores únicos (incluye 99 si
      Ballena aparece).
    - N_efectivo: len(numeros_observados). NUNCA max_num + 1.
    - min_num, max_num: min/max reales (max será 99 en la mayoría).
    - max_num_real: max excluyendo 99 (para reportes: "llega hasta 36").
    - tiene_ballena, tiene_delfin: bool.
    - huecos_reales: números en [min_num, max_num_real] que nunca
      aparecieron (excluye el hueco técnico 37-98).
    """
    valores = pd.unique(df_loteria.values.ravel())
    valores = [int(v) for v in valores if pd.notna(v)]
    numeros_observados = sorted(set(valores))

    tiene_ballena = BALLENA_CODIGO in numeros_observados
    tiene_delfin = DELFIN_CODIGO in numeros_observados

    if loteria in LOTERIAS_SIN_BALLENA and tiene_ballena:
        raise ValueError(
            f"{loteria} no debería contener el código {BALLENA_CODIGO} "
            "(está listada como sin Ballena). Revisar datos de entrada."
        )

    sin_ballena = [v for v in numeros_observados if v != BALLENA_CODIGO]
    max_num_real = max(sin_ballena) if sin_ballena else None
    min_num_real = min(sin_ballena) if sin_ballena else None

    huecos_reales = []
    if min_num_real is not None and max_num_real is not None:
        rango_completo = set(range(min_num_real, max_num_real + 1))
        huecos_reales = sorted(rango_completo - set(sin_ballena))

    return {
        "numeros_observados": numeros_observados,
        "N_efectivo": len(numeros_observados),
        "min_num": min(numeros_observados) if numeros_observados else None,
        "max_num": max(numeros_observados) if numeros_observados else None,
        "max_num_real": max_num_real,
        "tiene_ballena": tiene_ballena,
        "tiene_delfin": tiene_delfin,
        "huecos_reales": huecos_reales,
    }


def cross_validar_codificacion(df_loteria: pd.DataFrame, loteria: str) -> dict:
    """
    Módulo 0A / punto F: valida conteos de ceros (Delfín) y 99 (Ballena)
    antes de arrancar cualquier análisis.

    No lanza excepción por sí solo (los conteos pueden variar legítimamente
    lotería a lotería); retorna los conteos para que caracterizar() los
    reporte y el usuario los valide contra el histórico esperado.
    """
    n_ceros = int((df_loteria == 0).sum().sum())
    n_99 = int((df_loteria == BALLENA_CODIGO).sum().sum())
    warnings = []
    if loteria in LOTERIAS_SIN_BALLENA and n_99 > 0:
        warnings.append(
            f"{loteria}: se esperaba 0 apariciones de {BALLENA_CODIGO} "
            f"(sin Ballena) pero se encontraron {n_99}."
        )
    return {"loteria": loteria, "n_ceros_delfin": n_ceros, "n_99_ballena": n_99,
            "warnings": warnings}


def valor_para_estadistico_numerico(valor):
    """
    Para estadísticos sensibles a extremos (media, std, percentiles):
    tratar el 99 (Ballena) como si fuera 0, tal como indica la regla B del
    encargo. Uso: `serie.map(valor_para_estadistico_numerico).mean()`.

    NO usar esta función para chi², GAP, Markov o Runs — ahí el 99 es una
    categoría más entre las N_efectivo.
    """
    if pd.isna(valor):
        return np.nan
    valor = int(valor)
    return 0 if valor == BALLENA_CODIGO else valor
