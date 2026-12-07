# Análisis de complejidad experimental — decisiones y conclusiones

Datos analizados: `report_set_mega_test_00_2026-11-18_16:14:23.csv`
(10 000 ejecuciones, n = 10…1000 vértices en pasos de 10, 100 repeticiones por tamaño).

Script: `analisis_complejidad.py` → genera `resultados/` (reporte con todos los números en
`resultados/reporte.md`, tablas CSV y figuras en inglés).

```bash
python analisis_complejidad.py [ruta_csv]   # por defecto toma el report_*.csv de esta carpeta
```

---

## 1. Contexto del experimento

- El algoritmo calcula una secuencia de pasos (qué aristas activar en cada instante) para
  llevar una red de agentes a consenso. Las opiniones están en [0, 1].
- **Objetivo del experimento:** mostrar que el número de vértices del grafo afecta el
  tiempo de ejecución y el número total de comunicaciones, y estimar de forma experimental
  la complejidad del algoritmo en función de vértices y aristas.
- Columnas por fase del algoritmo (`build_alpha`, `build_tao`, `copy_all`):
  - `*_steps`: número de instantes de tiempo que tomó la fase.
  - `*_communications`: número de comunicaciones hechas en la fase (en un instante
    puede haber varias). Los steps son, en la práctica, la forma en que se reparten
    las comunicaciones en el tiempo.
- `tao`: valor objetivo del consenso. En estos experimentos es el punto medio entre la
  opinión mínima y la máxima.

## 2. Decisiones de análisis (y por qué)

| # | Decisión | Motivo |
|---|---|---|
| D1 | **Variables analizadas:** `n_verte_graph` vs `execution_time`, y `n_verte_graph` vs `total_comm = build_alpha_communications + build_tao_communications + copy_all_communications`. | Son las métricas de costo del algoritmo que se quieren relacionar con el tamaño del grafo. |
| D2 | **No se usa `tao`** (la columna se elimina al cargar). | Es el valor objetivo del consenso, definido por las opiniones iniciales; no es lo que evalúan estos experimentos. |
| D3 | **No se usan los `*_steps`** (se eliminan al cargar); solo comunicaciones. | Los steps se comportan de forma errática; las comunicaciones sí tienen una relación clara con n (confirmado también en un análisis previo). |
| D4 | **Medida de tendencia central principal: la mediana** por cada n (se reportan también la media y la media recortada al 10%). | Dentro de cada n la distribución tiene asimetría positiva (media > mediana) por una cola de ejecuciones caras; la mediana es robusta a eso. |
| D5 | **No se eliminan los "anómalos" masivos**; se modelan como tres regímenes definidos por `build_tao_communications`: `no build_tao phase` (= 0), `normal` (≤ 10⁵), `long build_tao phase` (> 10⁵). | Los métodos clásicos (IQR, z robusto) marcaban 8–27% de los datos: no son errores sino un comportamiento distinto y reproducible del algoritmo. |
| D6 | **Anómalos "verdaderos"**: residuo log-log del tiempo dentro de cada régimen con \|z robusto (MAD)\| > 3.5. | Una vez quitados la tendencia en n y el régimen, lo que sobra sí es candidato a ruido de medición. Listados en `resultados/anomalos.csv`. |
| D7 | **Estimación de complejidad:** (a) pendiente de la regresión log-log de la mediana por n, con IC 95% por bootstrap (2000 remuestreos dentro de cada n); (b) comparación por AIC de los modelos `a+b·n`, `a+b·n·log n`, `a+b·n²`, `a+b·n^k`. | La pendiente log-log estima el exponente k de n^k; el AIC compara formas funcionales penalizando parámetros (ΔAIC > 10 = evidencia fuerte en contra). |
| D8 | **Figuras en inglés**; texto del reporte en español. | Preferencia del autor. |
| D9 | Los resultados se expresan en función de **n**, no de m. | m es una función exacta de n en este conjunto (ver C1). |

## 3. Conclusiones

**C1 — n y m no se pueden separar con estos datos.**
m = 4n − 9 exactamente (R² = 1). Toda conclusión "O(n)" es igualmente "O(m)" u "O(n+m)".

**C2 — n afecta claramente ambas métricas.**
Kruskal–Wallis p ≈ 0 en ambas; Spearman ρ(n, tiempo) = 0.894, ρ(n, comunicaciones) = 0.938.

**C3 — Las comunicaciones totales crecen linealmente con n.**
Exponente 1.009 (IC 95% [1.004, 1.011]), R² = 0.9999. Mejor modelo ≈ 9 600·n.
`n·log n` (ΔAIC 222) y `n²` (ΔAIC 561) quedan descartados.

**C4 — El tiempo de ejecución crece de forma prácticamente lineal con n.**
Exponente 0.91 (IC 95% [0.90, 0.92]); el mejor modelo es a + b·n^0.97. El exponente < 1 se
debe a un costo fijo (~0.04 s) que pesa más en grafos pequeños. `n·log n` (ΔAIC 156) y `n²`
(ΔAIC 443) quedan descartados.

**C5 — El tiempo es proporcional a las comunicaciones.**
tiempo ≈ c₀ + c₁·copy_all_comm + c₂·build_tao_comm + c₃·build_alpha_comm explica R² = 0.994.
`copy_all_communications` es el 99.3% (mediana) del total de comunicaciones y es el término
que crece con n.

**C6 — Hay tres regímenes de ejecución:**

| Régimen | % | Característica |
|---|---|---|
| normal | 52% | `build_tao_communications` ≈ 10⁴ |
| long build_tao phase | 37% | `build_alpha_communications` = 0 y `build_tao_communications` entre 10⁵ y 4·10⁶ (~100× lo normal) |
| no build_tao phase | 11% | `build_tao_communications` = 0 |

- El costo extra del régimen largo **no depende de n** (ρ = 0.03, p = 0.10): es un costo
  aproximadamente constante sumado al costo lineal. Por eso su pendiente log-log aparente
  (~0.5) no significa que crezca más lento.
- La proporción de regímenes varía poco con n (χ² p = 0.0007, efecto pequeño).

**C7 — Ruido de medición:** solo 115 ejecuciones (1.15%) son anómalas dentro de su régimen.

## 4. Pendientes / trabajo futuro

1. **Variar la densidad con n fijo** (p.ej. n = 500 con m = 1000, 2000, 5000…) para separar
   el efecto de m del de n (ver C1).
2. **Investigar qué dispara el régimen largo**: por qué `build_alpha` no hace
   comunicaciones y `build_tao` hace ~100× más.
3. **Probar n más grandes** (≥ 10⁴) para confirmar que no aparece un término n·log n
   invisible en el rango actual.
4. Comparar contra la cota teórica del algoritmo, si existe.
