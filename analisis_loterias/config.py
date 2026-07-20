"""
Configuración global del proyecto de análisis de loterías de animalitos.

⚠️ REGLA CRÍTICA DE CODIFICACIÓN
--------------------------------
En las matrices de `matrices_loterias`, el animal Ballena (que en la tabla
tradicional de "animalitos" se identifica como el número "00") fue
re-codificado como 99 para poder distinguirlo del Delfín (que ocupa el 0).

    Delfín  -> 0
    Ballena -> 99  (NO es un valor fuera de rango / outlier)

Esta regla NO aplica a `granjamillonaria`, que no tiene Ballena ni Delfín
(rango 1..69, sin ceros, sin 99).
"""

from datetime import time

# --------------------------------------------------------------------------- #
# Códigos de animales "especiales"
# --------------------------------------------------------------------------- #
BALLENA_CODIGO = 99
DELFIN_CODIGO = 0

# --------------------------------------------------------------------------- #
# Mapa numero -> animal (tabla estándar de "Animalitos", 0-36).
# Esta tabla es de dominio público y ampliamente usada por las loterías de
# animalitos del Grupo A y B. Se valida contra N_efectivo=38 (37 valores
# 0-36 + Ballena=99).
# --------------------------------------------------------------------------- #
MAPA_ANIMALES_BASE = {
    0: "Delfín",
    1: "Carnero",
    2: "Toro",
    3: "Ciempiés",
    4: "Alacrán",
    5: "León",
    6: "Rana",
    7: "Perico",
    8: "Ratón",
    9: "Águila",
    10: "Tigre",
    11: "Gato",
    12: "Caballo",
    13: "Mono",
    14: "Paloma",
    15: "Zorro",
    16: "Oso",
    17: "Pavo",
    18: "Burro",
    19: "Chivo",
    20: "Cochino",
    21: "Gallo",
    22: "Camello",
    23: "Cebra",
    24: "Iguana",
    25: "Gallina",
    26: "Vaca",
    27: "Perro",
    28: "Zamuro",
    29: "Elefante",
    30: "Caimán",
    31: "Lapa",
    32: "Ardilla",
    33: "Pescado",
    34: "Venado",
    35: "Jirafa",
    36: "Culebra",
    BALLENA_CODIGO: "Ballena",
}

# --------------------------------------------------------------------------- #
# ⚠️ PLACEHOLDER — Grupo C (guacharoactivo, monjemillonario,
# elguacharitomillonario) usa una tabla extendida (hasta 75/74) que NO tengo
# forma de verificar de manera confiable. Para no inventar nombres de
# animales que podrían ser incorrectos en un contexto donde la precisión
# semántica importa, se generan etiquetas genéricas "Animal_NN" para los
# números 37+ y se deja este diccionario como punto único de edición.
#
# ACCIÓN REQUERIDA DEL USUARIO: reemplazar estas entradas con la tabla real
# de animalitos extendida que use tu operador de lotería antes de confiar en
# los reportes semánticos del Grupo C.
# --------------------------------------------------------------------------- #
MAPA_ANIMALES_EXTENDIDO_GRUPO_C: dict[int, str] = {
    # 37: "???",
    # 38: "???",
    # ... completar 37-74/75 con la tabla real del operador
}

# --------------------------------------------------------------------------- #
# chanceconanimalitos tiene rango {0..38, 99} (36 valores efectivos) según la
# validación empírica — incluye 2 números (37, 38) fuera de la tabla base de
# 0-36. Se marcan igual como placeholder si no están en MAPA_ANIMALES_BASE.
# --------------------------------------------------------------------------- #

# --------------------------------------------------------------------------- #
# granjamillonaria: caso especial, SIN Ballena ni Delfín. Rango 1..69.
# No existe mapa semántico "animal" para esta lotería en el contexto de este
# proyecto (podría ser un juego tipo "lotto" numérico puro); se deja vacío
# y el código de codificación.py debe devolver el propio número como texto.
# --------------------------------------------------------------------------- #
LOTERIAS_SIN_BALLENA = {"granjamillonaria"}

# --------------------------------------------------------------------------- #
# Metadatos por lotería (grupo estadístico, según validación empírica).
# --------------------------------------------------------------------------- #
GRUPO_A = {
    "lottoactivordominicana", "selvaplus", "megaanimal40", "lottoactivordint",
    "lagranjita", "lottoactivo", "la-ricachona", "ruletaactiva",
    "chanceconanimalitos", "lottorey", "lottoreal",
}
GRUPO_B = {"granjamillonaria"}
GRUPO_C = {"guacharoactivo", "monjemillonario", "elguacharitomillonario"}

TODAS_LAS_LOTERIAS = GRUPO_A | GRUPO_B | GRUPO_C

# Loterías con formato de horario "raro" documentado, para referencia y
# testing de util_horarios.py.
LOTERIAS_HORARIO_24H = {"lottoreal"}
LOTERIAS_HORARIO_ESPECIAL = {"monjemillonario", "la-ricachona"}

# --------------------------------------------------------------------------- #
# Umbrales de decisión (Módulo 4 — Markov)
# --------------------------------------------------------------------------- #
MARKOV_OBS_MIN_GRANULAR_JEFFREYS = 5.0
MARKOV_OBS_MIN_GRANULAR_LAPLACE = 2.0

ALPHA_JEFFREYS = 0.5
ALPHA_LAPLACE = 1.0

# Días para considerar una lotería "inactiva" (Módulo 1 / A3)
DIAS_INACTIVIDAD_UMBRAL = 30

# Nivel de significancia por defecto
ALPHA_SIGNIFICANCIA = 0.05

# Semillas de reproducibilidad
SEED = 42

# --------------------------------------------------------------------------- #
# Defaults de ejecución (ver Mensaje 1 / preguntas de aterrizaje)
# --------------------------------------------------------------------------- #
OUTPUT_DIR = "output"
DIAS_BACKTESTING_DEFAULT = 60
PERSISTENCIA_PREDICCIONES = "archivo"  # "archivo" | "bd" — ver README
