# Experimental complexity analysis

File: `report_set_mega_test_01_2026-12-07_00:37:32.csv`: 10000 runs, 100 graph sizes (n = 10…1000), 100 repetitions per size.

## 0. Caveat about the experimental design

The number of edges is an exact function of n: m = 4.00·n -9.00 (R² = 1.000000). Therefore **n and m are perfectly collinear**: with these data the effect of n cannot be separated from that of m. Any conclusion of the form "O(n)" is equally "O(m)" or "O(n+m)". Estimating the dependence on m separately needs experiments that vary the density at fixed n.

## 1. Central tendency and dispersion

**Execution time (s)** (all runs): mean = 1.096, median = 1.099, std = 0.6063, skewness = 0.20.

| n | mean | median | 10% trimmed mean | CV | skewness |
|---|---|---|---|---|---|
| 10 | 0.08155 | 0.02456 | 0.04713 | 1.554 | 2.458 |
| 100 | 0.3507 | 0.2174 | 0.2947 | 0.7162 | 1.7 |
| 500 | 1.095 | 0.9433 | 1.031 | 0.2937 | 1.554 |
| 1000 | 2.012 | 1.894 | 1.967 | 0.1552 | 1.217 |

**Total communications** (all runs): mean = 5.402e+06, median = 5.415e+06, std = 3.005e+06, skewness = 0.11.

| n | mean | median | 10% trimmed mean | CV | skewness |
|---|---|---|---|---|---|
| 10 | 3.151e+05 | 9.322e+04 | 1.813e+05 | 1.564 | 2.477 |
| 100 | 1.486e+06 | 9.406e+05 | 1.262e+06 | 0.6541 | 1.716 |
| 500 | 5.366e+06 | 4.719e+06 | 5.102e+06 | 0.229 | 1.609 |
| 1000 | 1.023e+07 | 9.554e+06 | 1.002e+07 | 0.1185 | 1.333 |

Mean > median for every n and both metrics: True. A positive skew means a tail of expensive runs, so the **median** (or the trimmed mean) is the recommended measure of central tendency to estimate the complexity.

- Execution time (s): Kruskal–Wallis H = 8045.4, p = 0; Spearman ρ(n, ·) = 0.895 (p = 0).
- Total communications: Kruskal–Wallis H = 8811.3, p = 0; Spearman ρ(n, ·) = 0.938 (p = 0).

## 2. Outliers

### 2.1 The runs form three regimes, not isolated "outliers"

| regime | runs | alpha_comm_median | tao_comm_median | copy_comm_median | time_median | comm_median | percent |
|---|---|---|---|---|---|---|---|
| long build_tao phase | 3664 | 0 | 1.63e+06 | 4.904e+06 | 1.41 | 6.679e+06 | 36.64 |
| no build_tao phase | 1092 | 4815 | 0 | 4.918e+06 | 0.9567 | 4.922e+06 | 10.92 |
| normal | 5244 | 3488 | 1.05e+04 | 4.566e+06 | 0.89 | 4.58e+06 | 52.44 |

- In the long regime, `build_alpha_communications` is at most 0 and `build_tao_communications` is between 1.01e+05 and 4.21e+06 (median 155× that of the normal regime). It happens in 37% of the runs, and for 100 of the 100 graph sizes.
- Association of its cost with n: Spearman ρ(n, build_tao_communications) = 0.042, p = 0.01.
- Association of the share of each regime with n (5 ranges of n): χ² p = 6e-05.
- Recommendation: do not remove these runs; they are real behaviour of the algorithm. Report the complexity per regime and overall. The mechanism behind the regimes is analysed in `generation_phase/`.

### 2.2 Classical detection within each n (1.5× IQR rule and robust MAD z > 3.5)

| Criterion | Flagged runs | % |
|---|---:|---:|
| execution_time_IQR | 898 | 9.0 |
| execution_time_robust_z | 1986 | 19.9 |
| total_comm_IQR | 942 | 9.4 |
| total_comm_robust_z | 2652 | 26.5 |

After separating by regime and removing the trend in n, only **97** runs (0.97%) have an unusual time (|robust z| > 3.5 of the log-log residual). These are candidates for measurement noise.

## 3. Experimental estimation of the complexity

### Execution time (s)

| Subset | log-log slope (median per n) | bootstrap 95% CI | R² |
|---|---:|---:|---:|
| all | 0.937 | [0.930, 0.940] | 0.9994 |
| long build_tao phase | 0.521 | [0.491, 0.557] | 0.9443 |
| no build_tao phase | 0.952 | [0.945, 0.959] | 0.9990 |
| normal | 0.938 | [0.936, 0.941] | 0.9994 |

Models fitted to the median per n (lower AIC = better; dAIC > 10 = strong evidence against):

| model | params | R2 | dAIC |
|---|---|---|---|
| a + b·n^k | 0.01568, 0.002113, 0.9816 | 0.9994 | 0 |
| a + b·n | 0.02754, 0.001854 | 0.9993 | 3.538 |
| a + b·n·log n | 0.1189, 0.0002609 | 0.9967 | 163.6 |
| a + b·n² | 0.3817, 1.721e-06 | 0.9352 | 460.2 |

### Total communications

| Subset | log-log slope (median per n) | bootstrap 95% CI | R² |
|---|---:|---:|---:|
| all | 1.009 | [1.006, 1.011] | 0.9999 |
| long build_tao phase | 0.586 | [0.563, 0.628] | 0.9558 |
| no build_tao phase | 1.016 | [1.013, 1.019] | 0.9998 |
| normal | 1.009 | [1.008, 1.010] | 1.0000 |

Models fitted to the median per n (lower AIC = better; dAIC > 10 = strong evidence against):

| model | params | R2 | dAIC |
|---|---|---|---|
| a + b·n | -2.623e+04, 9592 | 0.9998 | 0 |
| a + b·n^k | -1.614e+04, 9385, 1.003 | 0.9998 | 1.592 |
| a + b·n·log n | 4.45e+05, 1350 | 0.9977 | 220.8 |
| a + b·n² | 1.801e+06, 8.917 | 0.9387 | 550.4 |

### Components of the cost

- `copy_all_communications` is, in the median, 99.3% of the total communications; it is the term that grows with n.
- A linear model time ≈ c₀ + c₁·copy_all_comm + c₂·build_tao_comm + c₃·build_alpha_comm explains R² = 0.995 of the time: the time is essentially proportional to the number of communications (c₀ = 0.0253 s, c₁ = 1.9e-07 s/communication, c₂ = 2.58e-07 s/build_tao communication).

## Figures

![fig_boxplot_execution_time](fig_boxplot_execution_time.png)
![fig_boxplot_total_comm](fig_boxplot_total_comm.png)
![fig_build_tao_communications](fig_build_tao_communications.png)
![fig_dispersion_execution_time](fig_dispersion_execution_time.png)
![fig_dispersion_total_comm](fig_dispersion_total_comm.png)
![fig_hist_normalized_execution_time](fig_hist_normalized_execution_time.png)
![fig_hist_normalized_total_comm](fig_hist_normalized_total_comm.png)