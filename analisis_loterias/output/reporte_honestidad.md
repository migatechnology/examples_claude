# Reporte de honestidad estadística

Generado: 2026-07-20T13:52:08


> ⚠️ **Nota de codificación**: en todas las matrices (excepto `granjamillonaria`), el número **99 representa al animal Ballena** (el tradicional '00' de la tabla de animalitos, re-codificado para distinguirlo del Delfín = 0). El 99 **no es un outlier**: es una categoría más entre los N_efectivo valores observados. Todos los hallazgos de este reporte usan el nombre semántico del animal.


## Disclaimer general

Este análisis busca patrones estadísticos en datos históricos de sorteos de animalitos. Ningún hallazgo aquí implica que el sistema de generación sea predecible ni manipulable. Los p-valores significativos en series largas (miles de sorteos, decenas de categorías) pueden aparecer por múltiples comparaciones incluso bajo H0 verdadera; se aplicó corrección (Bonferroni/FDR) donde correspondía, pero el usuario debe interpretar todo con cautela. El score de madurez y las propuestas del Módulo 7 son **descriptivos**, no garantías.


## Semáforo de confianza por lotería

| Lotería | Color | Señales de evidencia | Detalle |
|---|---|---|---|
| chanceconanimalitos | verde | 3 | Chi² global significativo (Módulo 3.1): distribución no uniforme.; Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| elguacharitomillonario | verde | 3 | Alto % de NaN (22.6%): reduce confianza.; Chi² global significativo (Módulo 3.1): distribución no uniforme.; Enjaulamiento con evidencia estadística (Módulo 5.1).; 4 número(s) caliente(s) compartido(s) (Módulo 6.3). |
| granjamillonaria | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| guacharoactivo | verde | 4 | Chi² global significativo (Módulo 3.1): distribución no uniforme.; Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1).; 4 número(s) caliente(s) compartido(s) (Módulo 6.3). |
| lagranjita | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| lottoactivo | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| lottoactivordint | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| lottoactivordominicana | amarillo | 1 | Enjaulamiento con evidencia estadística (Módulo 5.1). |
| lottoreal | verde | 3 | Chi² global significativo (Módulo 3.1): distribución no uniforme.; Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| lottorey | gris | 2 | Lotería inactiva: excluida del vector N+1 vivo.; Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| megaanimal40 | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| monjemillonario | verde | 3 | Chi² global significativo (Módulo 3.1): distribución no uniforme.; Enjaulamiento con evidencia estadística (Módulo 5.1).; 4 número(s) caliente(s) compartido(s) (Módulo 6.3). |
| ruletaactiva | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| selvaplus | amarillo | 2 | Matriz de transición significativamente distinta de uniforme (Módulo 4.2).; Enjaulamiento con evidencia estadística (Módulo 5.1). |
| la-ricachona | amarillo | 1 | Enjaulamiento con evidencia estadística (Módulo 5.1). |

## Números calientes/fríos significativos por lotería


### chanceconanimalitos

- El número 99 (Ballena) está significativamente frío en chanceconanimalitos (freq observada 0.013 vs esperada 0.026, p=7.04e-18).
- El número 0 (Delfín) está significativamente caliente en chanceconanimalitos (freq observada 0.038 vs esperada 0.026, p=7.09e-12).

### elguacharitomillonario

- El número 39 (Animal_39 (sin verificar)) está significativamente caliente en elguacharitomillonario (freq observada 0.027 vs esperada 0.014, p=2.45e-10).
- El número 6 (Rana) está significativamente caliente en elguacharitomillonario (freq observada 0.026 vs esperada 0.014, p=1.15e-09).
- El número 19 (Chivo) está significativamente caliente en elguacharitomillonario (freq observada 0.026 vs esperada 0.014, p=4.7e-09).
- El número 16 (Oso) está significativamente caliente en elguacharitomillonario (freq observada 0.026 vs esperada 0.014, p=7.7e-09).
- El número 5 (León) está significativamente caliente en elguacharitomillonario (freq observada 0.024 vs esperada 0.014, p=1.42e-06).
- El número 17 (Pavo) está significativamente caliente en elguacharitomillonario (freq observada 0.023 vs esperada 0.014, p=6.54e-06).
- El número 75 (Animal_75 (sin verificar)) está significativamente frío en elguacharitomillonario (freq observada 0.009 vs esperada 0.014, p=0.0467).

### guacharoactivo

- El número 16 (Oso) está significativamente caliente en guacharoactivo (freq observada 0.028 vs esperada 0.014, p=2.48e-28).
- El número 6 (Rana) está significativamente caliente en guacharoactivo (freq observada 0.026 vs esperada 0.014, p=1.42e-22).
- El número 17 (Pavo) está significativamente caliente en guacharoactivo (freq observada 0.026 vs esperada 0.014, p=6.01e-22).
- El número 5 (León) está significativamente caliente en guacharoactivo (freq observada 0.026 vs esperada 0.014, p=6.01e-22).
- El número 75 (Animal_75 (sin verificar)) está significativamente frío en guacharoactivo (freq observada 0.006 vs esperada 0.014, p=2.64e-15).
- El número 27 (Perro) está significativamente frío en guacharoactivo (freq observada 0.008 vs esperada 0.014, p=1.62e-06).
- El número 36 (Culebra) está significativamente frío en guacharoactivo (freq observada 0.009 vs esperada 0.014, p=0.000572).
- El número 11 (Gato) está significativamente frío en guacharoactivo (freq observada 0.010 vs esperada 0.014, p=0.0214).
- El número 43 (Animal_43 (sin verificar)) está significativamente frío en guacharoactivo (freq observada 0.011 vs esperada 0.014, p=0.0266).
- El número 33 (Pescado) está significativamente frío en guacharoactivo (freq observada 0.011 vs esperada 0.014, p=0.0266).
- El número 71 (Animal_71 (sin verificar)) está significativamente frío en guacharoactivo (freq observada 0.011 vs esperada 0.014, p=0.0266).

### lottoactivo

- El número 27 (Perro) está significativamente frío en lottoactivo (freq observada 0.021 vs esperada 0.026, p=0.027).

### lottoreal

- El número 99 (Ballena) está significativamente caliente en lottoreal (freq observada 0.054 vs esperada 0.027, p=3.02e-40).

### monjemillonario

- El número 6 (Rana) está significativamente caliente en monjemillonario (freq observada 0.028 vs esperada 0.014, p=5.37e-14).
- El número 16 (Oso) está significativamente caliente en monjemillonario (freq observada 0.027 vs esperada 0.014, p=3.01e-12).
- El número 5 (León) está significativamente caliente en monjemillonario (freq observada 0.027 vs esperada 0.014, p=4.51e-12).
- El número 17 (Pavo) está significativamente caliente en monjemillonario (freq observada 0.026 vs esperada 0.014, p=7.97e-12).
- El número 2 (Toro) está significativamente frío en monjemillonario (freq observada 0.009 vs esperada 0.014, p=0.0152).

## Hot compartidos entre loterías (Módulo 6.3)

- El número 5 (León) está caliente compartido en 3 loterías del Grupo C: elguacharitomillonario, guacharoactivo, monjemillonario.
- El número 6 (Rana) está caliente compartido en 3 loterías del Grupo C: elguacharitomillonario, guacharoactivo, monjemillonario.
- El número 16 (Oso) está caliente compartido en 3 loterías del Grupo C: elguacharitomillonario, guacharoactivo, monjemillonario.
- El número 17 (Pavo) está caliente compartido en 3 loterías del Grupo C: elguacharitomillonario, guacharoactivo, monjemillonario.

## Falacia del jugador / madurez (Módulo 5.2)


### chanceconanimalitos

En chanceconanimalitos, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 99 (Ballena): score de madurez (GAP normalizado) = 12.18
- Número 22 (Camello): score de madurez (GAP normalizado) = 7.82
- Número 28 (Zamuro): score de madurez (GAP normalizado) = 2.27

### elguacharitomillonario

En elguacharitomillonario, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 9 (Águila): score de madurez (GAP normalizado) = 7.81
- Número 6 (Rana): score de madurez (GAP normalizado) = 5.17
- Número 64 (Animal_64 (sin verificar)): score de madurez (GAP normalizado) = 4.93

### granjamillonaria

En granjamillonaria, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 33 (33): score de madurez (GAP normalizado) = 6.32
- Número 36 (36): score de madurez (GAP normalizado) = 3.87
- Número 6 (6): score de madurez (GAP normalizado) = 3.39

### guacharoactivo

En guacharoactivo, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 38 (Animal_38 (sin verificar)): score de madurez (GAP normalizado) = 3.49
- Número 66 (Animal_66 (sin verificar)): score de madurez (GAP normalizado) = 3.27
- Número 74 (Animal_74 (sin verificar)): score de madurez (GAP normalizado) = 3.22

### lagranjita

En lagranjita, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 13 (Mono): score de madurez (GAP normalizado) = 3.85
- Número 7 (Perico): score de madurez (GAP normalizado) = 2.94
- Número 16 (Oso): score de madurez (GAP normalizado) = 2.40

### lottoactivo

En lottoactivo, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 34 (Venado): score de madurez (GAP normalizado) = 3.44
- Número 25 (Gallina): score de madurez (GAP normalizado) = 3.04
- Número 19 (Chivo): score de madurez (GAP normalizado) = 2.18

### lottoactivordint

En lottoactivordint, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 35 (Jirafa): score de madurez (GAP normalizado) = 3.39
- Número 7 (Perico): score de madurez (GAP normalizado) = 3.03
- Número 16 (Oso): score de madurez (GAP normalizado) = 2.83

### lottoactivordominicana

En lottoactivordominicana, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 16 (Oso): score de madurez (GAP normalizado) = 4.24
- Número 20 (Cochino): score de madurez (GAP normalizado) = 3.37
- Número 8 (Ratón): score de madurez (GAP normalizado) = 3.13

### lottoreal

En lottoreal, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 27 (Perro): score de madurez (GAP normalizado) = 3.29
- Número 28 (Zamuro): score de madurez (GAP normalizado) = 2.49
- Número 22 (Camello): score de madurez (GAP normalizado) = 1.85

### lottorey

En lottorey, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 99 (Ballena): score de madurez (GAP normalizado) = 7.67
- Número 0 (Delfín): score de madurez (GAP normalizado) = 7.15
- Número 35 (Jirafa): score de madurez (GAP normalizado) = 4.78

### megaanimal40

En megaanimal40, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 15 (Zorro): score de madurez (GAP normalizado) = 6.83
- Número 27 (Perro): score de madurez (GAP normalizado) = 2.84
- Número 22 (Camello): score de madurez (GAP normalizado) = 2.70

### monjemillonario

En monjemillonario, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 54 (Animal_54 (sin verificar)): score de madurez (GAP normalizado) = 5.67
- Número 45 (Animal_45 (sin verificar)): score de madurez (GAP normalizado) = 4.53
- Número 3 (Ciempiés): score de madurez (GAP normalizado) = 3.50

### ruletaactiva

En ruletaactiva, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 34 (Venado): score de madurez (GAP normalizado) = 2.50
- Número 5 (León): score de madurez (GAP normalizado) = 2.17
- Número 8 (Ratón): score de madurez (GAP normalizado) = 1.94

### selvaplus

En selvaplus, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 33 (Pescado): score de madurez (GAP normalizado) = 12.63
- Número 32 (Ardilla): score de madurez (GAP normalizado) = 2.68
- Número 10 (Tigre): score de madurez (GAP normalizado) = 2.17

### la-ricachona

En la-ricachona, el test empírico de enjaulamiento (Módulo 5.1) encontró al menos un bucket de GAP con desviación estadísticamente significativa respecto a 1/N_efectivo. El score de madurez tiene sustento estadístico limitado a esos buckets — no implica que el número esté 'forzado' a salir.

- Número 32 (Ardilla): score de madurez (GAP normalizado) = 2.90
- Número 6 (Rana): score de madurez (GAP normalizado) = 2.75
- Número 20 (Cochino): score de madurez (GAP normalizado) = 2.37

## Cross-validación de codificación (Módulo 0A.F)

| Lotería | Ceros (Delfín) | 99 (Ballena) | Tiene Ballena |
|---|---|---|---|
| chanceconanimalitos | 381 | 127 | True |
| elguacharitomillonario | 55 | 50 | True |
| granjamillonaria | 0 | 0 | False |
| guacharoactivo | 149 | 120 | True |
| lagranjita | 289 | 258 | True |
| lottoactivo | 289 | 282 | True |
| lottoactivordint | 280 | 247 | True |
| lottoactivordominicana | 334 | 325 | True |
| lottoreal | 0 | 466 | True |
| lottorey | 255 | 233 | True |
| megaanimal40 | 305 | 269 | True |
| monjemillonario | 66 | 64 | True |
| ruletaactiva | 279 | 247 | True |
| selvaplus | 285 | 272 | True |
| la-ricachona | 254 | 244 | True |
