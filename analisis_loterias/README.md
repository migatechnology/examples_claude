# Análisis de loterías de animalitos

Pipeline estadístico sobre 15 loterías de "animalitos", partiendo de un
diccionario `matrices_loterias: dict[str, pandas.DataFrame]` ya construido
por un script previo (este proyecto **no** carga base de datos ni
construye matrices — solo las consume).

## ⚠️ Regla crítica de codificación: 99 = Ballena

En **todas las matrices excepto `granjamillonaria`**, el animal Ballena
(el tradicional "00" de la tabla de animalitos) fue re-codificado como
**99** para poder distinguirlo del Delfín, que ocupa el **0**. Sin esta
conversión, `int("00") == int("0") == 0` y ambos animales quedarían
indistinguibles en pandas.

Implicaciones que todo el código respeta (ver `modulos/codificacion.py`):

- **El 99 NO es un outlier.** Es una categoría más entre los
  `N_efectivo` valores observados. Para chi², GAP, Markov, Runs test y
  cualquier estadístico de frecuencia se trata igual que cualquier otro
  número.
- **El rango no es contiguo.** Grupo A: `{0..36, 99}` → `N_efectivo = 38`
  (no 37). El "hueco" entre 37 y 98 no es ausencia de datos, es
  simplemente el hueco técnico de la codificación.
- **Para estadísticos sensibles a extremos** (media, std, percentiles) el
  99 se trata como si fuera 0 (`valor_para_estadistico_numerico`), para
  que no arrastre esos estadísticos hacia arriba artificialmente.
- **`granjamillonaria` es un caso especial**: no tiene Ballena ni Delfín
  (rango `{1..69}`, validado empíricamente: 0 apariciones de `0` y de
  `99`). El código detecta esto automáticamente y no aplica la regla del
  99 ahí.
- **`lottoreal` es otro caso especial descubierto empíricamente**: sí
  tiene Ballena (466 apariciones de 99) pero **no tiene Delfín** (0
  apariciones de `0`; su mínimo real es 1). `N_efectivo = 37` en vez de
  38. Esto no estaba anticipado en la especificación original y se validó
  contra los datos reales antes de construir el pipeline.
- Todos los reportes orientados a humanos traducen el número al nombre
  semántico del animal (`nombre_semantico(99, loteria) -> "Ballena"`).

## Otro hallazgo empírico relevante: orden cronológico de las filas

Contrario a lo asumido originalmente ("fila 0 = día más reciente"), el
orden real de las filas en las 15 matrices es **ascendente** por fecha
(fila 0 = fecha más antigua, última fila = fecha más reciente). El módulo
de caracterización (`modulos/caracterizacion.py`) detecta esto
automáticamente por lotería (columna `orden_ascendente`, parseando el
índice de fechas) en vez de asumir un orden fijo — todos los módulos que
dependen de secuencia temporal (GAP, Markov, Runs test, inter-lotería,
backtesting) usan ese flag para reconstruir la secuencia cronológica
correcta.

## Mapa número → animal

Se usa la tabla estándar y pública de "Animalitos" (0=Delfín, 1=Carnero,
..., 36=Culebra, 99=Ballena) para los Grupos A y B — ver
`config.MAPA_ANIMALES_BASE`.

**Grupo C** (`guacharoactivo`, `monjemillonario`, `elguacharitomillonario`)
usa una tabla extendida (hasta 72-75) que **no pudo verificarse de forma
confiable**. Los números 37+ de esas loterías se reportan como
`Animal_NN (sin verificar)` en vez de inventar un nombre. Para completar
esto correctamente, editar `config.MAPA_ANIMALES_EXTENDIDO_GRUPO_C` con la
tabla real del operador.

## Estructura del proyecto

```
analisis_loterias/
├── requirements.txt
├── README.md
├── config.py                    # constantes, mapa de animales, grupos
├── modulos/
│   ├── codificacion.py          # Módulo 0A — regla 99=Ballena
│   ├── util_horarios.py         # Módulo 0B — normalización 12h/24h
│   ├── caracterizacion.py       # Módulo 1
│   ├── descriptivo.py           # Módulo 2
│   ├── inferencial.py           # Módulo 3
│   ├── markov.py                # Módulo 4
│   ├── enjaulamiento.py         # Módulo 5
│   ├── inter_loteria.py         # Módulo 6
│   ├── ensemble.py              # Módulo 7
│   ├── reporte.py               # Módulo 8
│   └── backtesting.py           # Módulo 9
├── output/
│   ├── vector_propuestas.xlsx
│   ├── reporte_honestidad.md
│   ├── predicciones.csv         # persistencia de backtesting (ver abajo)
│   └── figuras/
├── notebooks/
│   └── analisis_completo.ipynb
└── main.py
```

## Uso

```bash
pip install -r requirements.txt
python main.py /ruta/a/matrices_loterias.pkl [output_dir] [dias_backtesting]
```

O desde un notebook/REPL donde `matrices_loterias` ya está en memoria:

```python
from main import main
resultados = main(matrices_loterias, output_dir="output", dias_backtesting=60)
```

## Decisiones de aterrizaje (defaults usados, ver disclaimer)

Estas se confirmaron con datos reales pero no hubo confirmación
interactiva del usuario sobre parámetros de configuración; se usaron los
defaults recomendados:

- **Directorio de salida**: `output/`.
- **Días de backtesting**: 60 (parametrizable en `main()`/CLI).
- **Persistencia de predicciones**: archivo (`output/predicciones.csv`),
  no tabla `predicciones` de base de datos — este proyecto no abre
  conexión a BD.
- **Mapa número→animal**: reconstruido en `config.py` a partir de la
  tabla pública estándar de animalitos (Grupo A/B); Grupo C queda con
  placeholders explícitos pendientes de la tabla real del operador.

## Limitación documentada del backtesting (Módulo 9)

El walk-forward real (sin look-ahead) recalcula Markov y GAP con datos
truncados en cada paso, pero por costo computacional **no** recalcula el
ensemble completo de horario/inter-lotería en cada paso — usa una versión
reducida (Markov + GAP + uniforme). Ver docstring de
`modulos/backtesting.py`.

## Reproducibilidad

Semilla fija (`config.SEED = 42`) en todas las rutinas Monte Carlo /
permutacionales (numpy `default_rng`).
