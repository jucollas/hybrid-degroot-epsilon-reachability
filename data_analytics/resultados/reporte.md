# Análisis de complejidad experimental

Archivo: `report_set_mega_test_00_2026-11-18_16:14:23.csv` — 10000 ejecuciones, 100 tamaños de grafo (n = 10…1000), 100 repeticiones por tamaño.

## 0. Advertencia de diseño experimental

El número de aristas es una función exacta de n: m = 4.00·n -9.00 (R² = 1.000000). Por tanto **n y m son perfectamente colineales**: con estos datos no es posible separar el efecto de n del de m. Cualquier conclusión del tipo "O(n)" es igualmente "O(m)" o "O(n+m)". Para estimar la dependencia en m por separado se necesitan experimentos que varíen la densidad con n fijo.

## 1. Tendencia central y dispersión

**Tiempo de ejecución (s)** (global): media = 1.115, mediana = 1.113, desv. est. = 0.6032, asimetría = 0.19.

| n | media | mediana | media recortada 10% | CV | asimetría |
|---|---|---|---|---|---|
| 10 | 0.1049 | 0.02845 | 0.07081 | 1.389 | 1.869 |
| 100 | 0.3961 | 0.2377 | 0.3374 | 0.7297 | 1.499 |
| 500 | 1.135 | 0.9605 | 1.067 | 0.2964 | 1.546 |
| 1000 | 1.997 | 1.89 | 1.949 | 0.146 | 1.466 |

**Comunicaciones totales** (global): media = 5.4e+06, mediana = 5.397e+06, desv. est. = 2.976e+06, asimetría = 0.10.

| n | media | mediana | media recortada 10% | CV | asimetría |
|---|---|---|---|---|---|
| 10 | 3.992e+05 | 9.372e+04 | 2.632e+05 | 1.438 | 1.874 |
| 100 | 1.565e+06 | 9.402e+05 | 1.337e+06 | 0.6671 | 1.55 |
| 500 | 5.456e+06 | 4.73e+06 | 5.187e+06 | 0.2336 | 1.55 |
| 1000 | 1.007e+07 | 9.537e+06 | 9.856e+06 | 0.1117 | 1.635 |

Dentro de cada n la media es mayor que la mediana (asimetría positiva): hay una cola de ejecuciones caras. Por eso la **mediana** (o la media recortada) es la medida de tendencia central recomendada para estimar la complejidad.

- Tiempo de ejecución (s): Kruskal–Wallis H = 8021.6, p = 0; Spearman ρ(n, ·) = 0.894 (p = 0).
- Comunicaciones totales: Kruskal–Wallis H = 8819.6, p = 0; Spearman ρ(n, ·) = 0.938 (p = 0).

## 2. Datos anómalos

### 2.1 Las ejecuciones forman tres regímenes, no son "outliers" aislados

| regimen | ejecuciones | alpha_comm_mediana | tao_comm_mediana | copy_comm_mediana | tiempo_mediana | comm_mediana | porcentaje |
|---|---|---|---|---|---|---|---|
| long build_tao phase | 3718 | 0 | 1.625e+06 | 4.792e+06 | 1.404 | 6.532e+06 | 37.18 |
| no build_tao phase | 1115 | 4995 | 0 | 5.214e+06 | 1.039 | 5.217e+06 | 11.15 |
| normal | 5167 | 3318 | 1.052e+04 | 4.579e+06 | 0.9204 | 4.592e+06 | 51.67 |

- En el régimen lento `build_alpha_communications` vale 0 y `build_tao_communications` está entre 10⁵ y 4·10⁶ (≈100× lo normal). Ocurre en ~37% de las ejecuciones y en todos los tamaños.
- Su costo **no depende de n** (Spearman ρ(n, build_tao_communications) = 0.027, p = 0.096): es un costo extra aproximadamente constante que se suma al costo que sí crece con n.
- La proporción de cada régimen cambia poco con n (χ² p = 0.00065).
- Recomendación: no eliminar estas ejecuciones; son comportamiento real del algoritmo. Investigar qué lo dispara (p.ej. qué hace que la fase build_alpha no realice comunicaciones). Reportar la complejidad por régimen y en conjunto.

### 2.2 Detección clásica por cada n (regla IQR 1.5× y z robusto MAD > 3.5)

| Criterio | Ejecuciones marcadas | % |
|---|---:|---:|
| execution_time_IQR | 840 | 8.4 |
| execution_time_z_robusto | 1970 | 19.7 |
| total_comm_IQR | 893 | 8.9 |
| total_comm_z_robusto | 2662 | 26.6 |

Tras separar por régimen y quitar la tendencia en n, solo **115** ejecuciones (1.15%) tienen un tiempo anómalo (|z robusto| > 3.5 del residuo log-log). Esas sí son candidatas a ruido de medición.

## 3. Estimación experimental de la complejidad

### Tiempo de ejecución (s)

| Subconjunto | pendiente log-log (mediana por n) | IC 95% bootstrap | R² |
|---|---:|---:|---:|
| todas | 0.910 | [0.902, 0.915] | 0.9991 |
| long build_tao phase | 0.479 | [0.456, 0.525] | 0.9362 |
| no build_tao phase | 0.924 | [0.917, 0.941] | 0.9989 |
| normal | 0.919 | [0.917, 0.923] | 0.9992 |

Modelos ajustados a la mediana por n (menor AIC = mejor; dAIC > 10 = evidencia fuerte en contra):

| modelo | params | R2 | dAIC |
|---|---|---|---|
| a + b·n^k | 0.02629, 0.002226, 0.9748 | 0.9992 | 0 |
| a + b·n | 0.04273, 0.001861 | 0.9992 | 6.548 |
| a + b·n·log n | 0.1345, 0.0002619 | 0.9963 | 156 |
| a + b·n² | 0.3983, 1.727e-06 | 0.9348 | 443.2 |

### Comunicaciones totales

| Subconjunto | pendiente log-log (mediana por n) | IC 95% bootstrap | R² |
|---|---:|---:|---:|
| todas | 1.009 | [1.004, 1.011] | 0.9999 |
| long build_tao phase | 0.561 | [0.539, 0.605] | 0.9514 |
| no build_tao phase | 1.019 | [1.017, 1.023] | 0.9998 |
| normal | 1.009 | [1.008, 1.010] | 1.0000 |

Modelos ajustados a la mediana por n (menor AIC = mejor; dAIC > 10 = evidencia fuerte en contra):

| modelo | params | R2 | dAIC |
|---|---|---|---|
| a + b·n^k | 2869, 8911, 1.011 | 0.9998 | 0 |
| a + b·n | -3.147e+04, 9605 | 0.9998 | 3.365 |
| a + b·n·log n | 4.399e+05, 1352 | 0.998 | 222.5 |
| a + b·n² | 1.796e+06, 8.935 | 0.9402 | 561.2 |

### Componentes del costo

- `copy_all_communications` aporta en mediana el 99.3% de las comunicaciones totales; es el término que crece con n.
- Un modelo lineal tiempo ≈ c₀ + c₁·copy_all_comm + c₂·build_tao_comm + c₃·build_alpha_comm explica R² = 0.994 del tiempo: el tiempo es básicamente proporcional al número de comunicaciones (c₀ = 0.038 s, c₁ = 1.91e-07 s/comunicación, c₂ = 2.61e-07 s/comunicación tao).

## Figuras

![fig_boxplot_execution_time](fig_boxplot_execution_time.png)
![fig_boxplot_total_comm](fig_boxplot_total_comm.png)
![fig_build_tao_communications](fig_build_tao_communications.png)
![fig_dispersion_execution_time](fig_dispersion_execution_time.png)
![fig_dispersion_total_comm](fig_dispersion_total_comm.png)
![fig_hist_normalizado_execution_time](fig_hist_normalizado_execution_time.png)
![fig_hist_normalizado_total_comm](fig_hist_normalizado_total_comm.png)