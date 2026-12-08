# Numbers of the chapter Experimental Results

Report: `report_set_mega_test_01_2026-12-07_00:37:32.csv`; results: `results_set_mega_test_01/`; generation phase: `generation_stats.csv`

## Setup

- Runs: 10000; |V| = 10…1000 (100 sizes), 100–100 per size.
- |E| = 4|V| − 9 in every run: True.
- tau ∈ [0.430, 0.556] (exact: [0.43004949, 0.55631204]).
- Total computing time of the constructions: 3.04 h (mean 1.10 s per run).

## Table table:experiments-summary

| |V| | time median | time mean | COMM median | COMM mean |
|---|---|---|---|---|
| 10 | 0.025 | 0.082 | 9.322e+04 | 3.151e+05 |
| 100 | 0.217 | 0.351 | 9.406e+05 | 1.486e+06 |
| 500 | 0.943 | 1.095 | 4.719e+06 | 5.366e+06 |
| 1000 | 1.894 | 2.012 | 9.554e+06 | 1.023e+07 |

Mean > median for every |V| (both metrics): True.

## Dependence on |V|

- execution_time: Kruskal–Wallis H = 8045.4 (df = 99), p = 0 (p = 0 in double precision means p < 1e-300); Spearman ρ = 0.895 (p = 0).
- total_comm: Kruskal–Wallis H = 8811.3 (df = 99), p = 0 (p = 0 in double precision means p < 1e-300); Spearman ρ = 0.938 (p = 0).

## Order of growth

### execution_time

- Log-log slope = 0.937, bootstrap 95% CI [0.930, 0.940], R² = 0.9994. Does the CI exclude 1? True.

| model | params | R² | ΔAIC |
|---|---|---|---|
| a + b·n^k | 0.01568, 0.002113, 0.9816 | 0.9994 | 0.0 |
| a + b·n | 0.02754, 0.001854 | 0.9993 | 3.5 |
| a + b·n·log n | 0.1189, 0.0002609 | 0.9967 | 163.6 |
| a + b·n² | 0.3817, 1.721e-06 | 0.9352 | 460.2 |

### total_comm

- Log-log slope = 1.009, bootstrap 95% CI [1.006, 1.011], R² = 0.9999. Does the CI exclude 1? True.

| model | params | R² | ΔAIC |
|---|---|---|---|
| a + b·n | -2.623e+04, 9592 | 0.9998 | 0.0 |
| a + b·n^k | -1.614e+04, 9385, 1.003 | 0.9998 | 1.6 |
| a + b·n·log n | 4.45e+05, 1350 | 0.9977 | 220.8 |
| a + b·n² | 1.801e+06, 8.917 | 0.9387 | 550.4 |

## Where the cost comes from

- Median of COMM(S_cln)/COMM(S) = 99.3%.
- Median of COMM(S_cln)/(|V|−1) (average of n_h over the agents h ≠ r): |V|=10: 8707; |V|=1000: 9431; maximum over all runs: 1.035e+04.
  (For comparison, COMM(S_cln)/|V|: |V|=10: 7836; |V|=1000: 9422.)
- time ≈ β0 + β1·COMM(S_cln) + β2·COMM(S_gen) + β3·COMM(S_set): R² = 0.995; β0 = 0.025 s (±0.0008); β1 = 0.190 μs (±0.0002); β2 = 0.258 μs (±0.0005); β3 = 0.034 μs (±0.154) [± = bootstrap standard error, 2000 resamples of runs, seed 0].
- COMM(S_set): maximum 26412, median (all runs) 1458, median (non-empty S_set) 3972.

## Regimes of the generation phase (Table table:experiments-regimes)

| regime | % | med COMM(S_set) | med COMM(S_gen) | med time (s) | med COMM(S) |
|---|---|---|---|---|---|
| empty | 10.9 | 4815 | 0 | 0.96 | 4.922e+06 |
| short | 52.4 | 3488 | 1.05e+04 | 0.89 | 4.58e+06 |
| long | 36.6 | 0 | 1.63e+06 | 1.41 | 6.679e+06 |

- Short: COMM(S_gen) between 2 and 99474 (median 1.05e+04; quartiles 9694–1.105e+04).
- Long: COMM(S_gen) between 100848 and 4206608 (median 1.63e+06); ratio of medians long/short = 155.
- Runs with 3·10⁴ < COMM(S_gen) ≤ 3·10⁵ (between the bands): 299.
- Long runs with empty S_set: 3664 of 3664.
- Spearman ρ(|V|, COMM(S_gen)) over the 3664 long runs: ρ = 0.042, p = 0.01.
- Median COMM(S_gen) of the long runs in each fifth of the range of |V|: (9.01, 208.0]: 1.54e+06; (208.0, 406.0]: 1.72e+06; (406.0, 604.0]: 1.58e+06; (604.0, 802.0]: 1.68e+06; (802.0, 1000.0]: 1.68e+06 (between 1.54e+06 and 1.72e+06).
- Theil–Sen slope of COMM(S_gen) on |V| over the long runs: 159 communications per agent (1.7% of the median COMM(S_cln)/(|V|−1) at |V| = 1000).
- Share of the regimes vs |V| (5 ranges): χ² = 33.0, df = 8, p = 6e-05.

regime           long build_tao phase  no build_tao phase  normal
n                                                                
(9.01, 208.0]                    32.3                 9.9    57.8
(208.0, 406.0]                   36.4                11.9    51.7
(406.0, 604.0]                   38.8                10.6    50.6
(604.0, 802.0]                   38.4                11.0    50.6
(802.0, 1000.0]                  37.3                11.2    51.4

- Runs with an unusual time within their regime: 97 (0.97%).

## Instrumented re-execution (S_set and S_gen) on the same instances

- Rows: 10000; edge alpha: {(0, 1): 10000}; P_u: {'1-2-0': 10000}; |P_u|: {2: 10000}.
- λ of S_λ: [2.49756244e-05].
- Root r of S_cln: {0: 8072, 1: 1928}.
- Regimes: {'empty': 1092, 'short': 5244, 'long': 3664}.

Non-empty S_set by regime:

set_nonempty  False  True 
regime                    
empty             4   1088
short           172   5072
long           3664      0

- Non-empty S_set: 6160 runs; their regimes: {'empty': 1088, 'short': 5072, 'long': 0}.
- Empty S_set: 3840 runs, of which long: 3664.

Medians by regime:

regime               empty         short          long
delta0            0.416466      0.409330  6.998477e-01
dist_tao          0.000025      0.000166  2.286345e-01
dist_tao_rel      0.000065      0.000462  3.489074e-01
iters             0.000000    827.500000  1.052500e+03
op_iii            0.000000      1.000000  5.980000e+02
op_i              0.000000    816.000000  0.000000e+00
op_ii             0.000000      0.000000  0.000000e+00
path_calls        0.000000      1.000000  8.255000e+02
comm_per_cloning       NaN   9245.000000  2.443924e+03
path_comm         0.000000   9469.000000  1.628629e+06
direct_comm       0.000000    829.000000  1.728000e+03
gen_comm          0.000000  10496.000000  1.629926e+06

- Short runs (all): median distance from tau to the closest endpoint 0.000166; iterations 828 (S_(i): 816); clonings of P_u 1; median ζ|x_u − x_v| 0.000409.
- Short runs with non-empty S_set (5072): median distance from tau to the closest endpoint 0.000161; median ζ|x_u − x_v| 0.000409; median iterations 837; all the iterations but one apply S_(i) and P_u is cloned once in 88.4% of them.
- Long runs: median relative distance from tau to the closest endpoint 0.349; never apply S_(i): 69.2%; more than half of the iterations apply S_(ii) or S_(iii) (and clone P_u): 84.0%; S_(iii) in more than half of the iterations: 68%.
- Long runs: share of COMM(S_gen) due to the clonings along P_u: minimum 98.5%, median 99.9%.
- Long runs: Spearman ρ(|V|, |x_u − x_v|) = 0.087 (p = 1.2e-07).
- Long run with the median COMM(S_gen) (t_820_88.txt, |V| = 820): COMM(S_gen) = 1630157; iterations = 561 (S_(iii): 561, S_(i): 0, S_(ii): 0); clonings of P_u = 561, with 2904 communications on average (total 1629035, 99.9% of COMM(S_gen)); |x_u − x_v| = 0.743; relative distance from tau to the closest endpoint = 0.337.
- Bound per cloning ζ⁻¹ ln(ζ|x_u − x_v|/λ) with |x_u − x_v| = 0.70 (median of the long runs): 3333 communications per edge of P_u.
- Final distance |y_r − tau| / ε (median) = 0.001; λ of S_cln ∈ [5e-05, 0.0001].

### Levels L of the BFS tree of S_cln (counting the root)

- All runs: min 3, median 5, max 7.
- 10 ≤ |V| ≤ 60: median 4, range 3–6, distribution {3: 78, 4: 330, 5: 182, 6: 10}.
- 70 ≤ |V| ≤ 200: median 5, range 4–7, distribution {4: 179, 5: 1029, 6: 191, 7: 1}.
- 210 ≤ |V| ≤ 500: median 5, range 4–7, distribution {4: 8, 5: 1814, 6: 1143, 7: 35}.
- 510 ≤ |V| ≤ 1000: median 6, range 5–7, distribution {5: 1445, 6: 3366, 7: 189}.
- Median of L by |V|: it changes at |V| = [20, 60, 400, 410, 440, 450, 460, 480, 490, 500, 510]; values [3.0, 4.0, 5.0, 5.5, 6.0].
- Spearman ρ(|V|, L) = 0.553.
- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = 3: 1.1e+04.
- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = 4: 1.129e+04.
- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = 5: 1.151e+04.
- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = 6: 1.17e+04.
- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = 7: 1.185e+04.
- From |V| = 10 to |V| = 1000: median L 3 → 6; the bound grows by 6.3%; the median COMM(S_cln)/(|V|−1) grows by 8.3%.
- COMM(S_cln)/(|V|−1) ≤ the bound of its own run in 100.0% of the runs; ratio observed/bound: median 0.803, max 0.887.