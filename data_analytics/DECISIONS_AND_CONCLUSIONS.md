# Experimental complexity analysis: decisions and conclusions

This folder holds the raw results and the analysis of **set_mega_test_01**, the run that the
thesis presents (chapter *Experimental Results*). How to reproduce every result is in
[`README.md`](README.md).

There were two runs of the experiment, with the same design, the same implementation of the
construction, the same computer and the same analysis methodology. Only the second one is
reproducible, and it is the only one that the thesis uses.

| Run | Report | Graphs |
|---|---|---|
| set_mega_test_00 (first) | `report_set_mega_test_00_2026-11-18_16:14:23.csv`, with its analysis in `resultados/`; removed from this folder, kept in the history of the repository (commit `edcf06e`, folder `data_analytics/`) | generator seeded from the clock: **not reproducible** |
| set_mega_test_01 (thesis) | `report_set_mega_test_01_2026-12-07_00:37:32.csv` (this folder), analysis in `results_set_mega_test_01/` | fixed seed 123: **reproducible** |

---

## 1. Context of the experiment

- The engine computes a communication schedule (which edges to activate at each time step)
  that brings a network of agents to ε-consensus at a target opinion. Opinions are in [0, 1].
- **Goal of the experiment:** show how the number of agents affects the execution time and
  the total number of communications, and estimate experimentally the complexity of the
  algorithm as a function of the number of agents and edges.
- Columns per phase of the algorithm (`build_alpha`, `build_tao`, `copy_all`; in the thesis
  $S_{\mathrm{set}}$, $S_{\mathrm{gen}}$ and $S_{\mathrm{cln}}$):
  - `*_steps`: number of time steps of the phase;
  - `*_communications`: number of communications (edge activations) of the phase; one time
    step may contain several.
- `tao`: target opinion of the consensus. In these experiments it is the midpoint between
  the minimum and the maximum opinion.

## 2. The reproducible run (set_mega_test_01)

### 2.1 What changed and what did not

- **Only the seed of the graph generator changed.** In the first run,
  `tools/graph_generation/gen.cpp` used a global `std::mt19937` seeded with `steady_clock`,
  so the graphs could not be generated again. Now a `Generator` class receives the seed
  (fixed to 123 in `generate_set_mega_test.cpp`) and generates the whole set in a fixed
  order (increasing n, 100 graphs for each n).
- Everything else is the same: the generation process and its parameters (2 incoming and
  2 outgoing edges per new agent, initial 3-cycle, influence 0.001 on every edge, opinions
  by Louvain community), the implementation of the construction (`src/engine.py`,
  unchanged between commits `a05d6d0` and `1c38cca`), tau = midpoint, eps = 1e-4, the design
  (n = 10…1000, 100 graphs per n) and the computer (Intel Core i7-14700, 16 GB of RAM,
  Fedora Linux 40, Python 3.12.10).
- Code used to generate the graphs and run the experiment: commit `1c38cca`. Later commits
  change only the README and this folder.

### 2.2 Reproducibility checks (2026-12-07)

1. Regenerating the set (`g++ -O3`, GCC 16.2.1; `./gen_set.out 10 1000 10 100`, 42 s) gives
   10 000 files **byte-identical** to the ones used in the experiment.
2. The report corresponds to those graphs: in the 10 000 rows, |E| and tau (midpoint of the
   opinions of the file) match (|Δtau| ≤ 6·10⁻¹⁷).
3. The construction is deterministic: the instrumented re-execution of the set-up and
   generation phases (`generation_phase/instrument_generation.py`) reproduces exactly
   COMM(S_set), COMM(S_gen) and tau of the 10 000 rows of the report, checked row by row by
   the script itself.
4. The analysis pipeline is the same as for the first run: the statistics of
   `complexity_analysis.py` did not change (only its input/output and the language of its
   text), and on the first report they reproduce the results of the first analysis.

The execution times cannot be reproduced exactly (they depend on the computer and its
load); the communications can. On the same computer, the total time of the constructions
(3.04 h vs 3.10 h) and the cost per communication (β1 = 0.190 μs vs 0.191 μs) are
practically the same in both runs.

## 3. Analysis decisions (and why)

| # | Decision | Reason |
|---|---|---|
| D1 | **Variables analysed:** `n_verte_graph` vs `execution_time`, and `n_verte_graph` vs `total_comm = build_alpha_communications + build_tao_communications + copy_all_communications`. | They are the cost measures of the algorithm that we want to relate to the size of the graph. |
| D2 | **`tao` is not used** (the column is dropped when loading). | It is the target of the consensus, defined by the initial opinions; it is not what these experiments evaluate. |
| D3 | **The `*_steps` are not used** (dropped when loading); only communications. | The steps behave erratically; the communications have a clear relation with n (also confirmed in an earlier analysis). |
| D4 | **Main measure of central tendency: the median** for each n (the mean and the 10% trimmed mean are also reported). | Within each n the distribution is positively skewed (mean > median) by a tail of expensive runs; the median is robust to it. |
| D5 | **The mass "outliers" are not removed**; they are modelled as three regimes defined by `build_tao_communications`: `no build_tao phase` (= 0), `normal` (≤ 10⁵), `long build_tao phase` (> 10⁵). In the thesis: empty, short and long generation phase. | The classical methods (IQR, robust z) flag 9–27% of the data: these are not errors but a different, reproducible behaviour of the algorithm. |
| D6 | **"True" outliers**: log-log residual of the time within each regime with \|robust z (MAD)\| > 3.5. | Once the trend in n and the regime are removed, what remains is a candidate for measurement noise. Listed in `results_set_mega_test_01/outliers.csv`. |
| D7 | **Complexity estimation:** (a) slope of the log-log regression of the median per n, with a bootstrap 95% CI (2000 resamples within each n); (b) AIC comparison of the models `a+b·n`, `a+b·n·log n`, `a+b·n²`, `a+b·n^k`. | The log-log slope estimates the exponent k of n^k; the AIC compares functional forms penalizing parameters (ΔAIC > 10 = strong evidence against). |
| D8 | **Figures, code and reports in English.** | Same language as the thesis and the rest of the repository. |
| D9 | Results are expressed as functions of **n**, not m. | m is an exact function of n in this set (see C1). |

## 4. Conclusions (set_mega_test_01)

The numbers below are in `results_set_mega_test_01/report.md` and
`results_set_mega_test_01/thesis_numbers.md`.

**C1. n and m cannot be separated with these data.**
m = 4n − 9 exactly (R² = 1). Every "O(n)" conclusion is equally "O(m)" or "O(n+m)".

**C2. n clearly affects both measures.**
Kruskal–Wallis p ≈ 0 for both (H = 8045.4 for the time, 8811.3 for the communications;
99 degrees of freedom); Spearman ρ(n, time) = 0.895, ρ(n, communications) = 0.938.

**C3. The total communications grow almost linearly with n.**
Log-log exponent 1.009 (95% CI [1.006, 1.011]), R² = 0.9999. The best model by AIC is
a + b·n with b ≈ 9 592 communications per agent; a + b·n^k (k = 1.003) is almost as good
(ΔAIC 1.6). `n·log n` (ΔAIC 220.8) and `n²` (ΔAIC 550.4) are rejected. The CI excludes 1:
the growth is very slightly superlinear, which is consistent with the slow growth of the
number of BFS levels L of the cloning phase (C9).

**C4. The execution time grows almost linearly with n.**
Exponent 0.937 (95% CI [0.930, 0.940]); the best model is a + b·n^0.982 with a = 0.016 s
(linear: ΔAIC 3.5). The exponent below 1 comes from a fixed cost that weighs more on small
graphs. `n·log n` (ΔAIC 163.6) and `n²` (ΔAIC 460.2) are rejected.

**C5. The time is proportional to the communications.**
time ≈ β0 + β1·COMM(S_cln) + β2·COMM(S_gen) + β3·COMM(S_set) explains R² = 0.995 of the time,
with β0 = 0.025 s, β1 = 0.190 μs and β2 = 0.258 μs per communication (β3 = 0.03 ± 0.15 μs is
not distinguishable from 0). `copy_all_communications` is 99.3% (median) of the total
communications and is the term that grows with n.

**C6. There are three regimes of the generation phase:**

| Regime | % | Feature |
|---|---|---|
| normal (short) | 52.4 | `build_tao_communications` between 2 and 99 474 (median 1.05·10⁴) |
| long build_tao phase | 36.6 | `build_alpha_communications` = 0 in all of them and `build_tao_communications` between 1.01·10⁵ and 4.21·10⁶ (median 1.63·10⁶, 155× the short median) |
| no build_tao phase (empty) | 10.9 | `build_tao_communications` = 0 |

- The extra cost of the long regime depends only very weakly on n: over the 3664 long
  runs, Spearman ρ(n, COMM(S_gen)) = 0.042, p = 0.01. The median in each fifth of the range
  of n lies between 1.54·10⁶ and 1.72·10⁶ with no monotone trend, and the Theil–Sen slope is
  about 159 communications per agent (1.7% of the cost per agent of the cloning phase). It
  does not change the order of growth. Its apparent log-log slope (about 0.59) does not mean
  that it grows more slowly: it is a nearly constant cost added to the linear one.
- The share of each regime changes little with n (χ² p = 6·10⁻⁵, small effect): the long
  runs are 32% for n ≤ 208 and 36–39% in the other four fifths of the range.

**C7. Measurement noise:** only 97 runs (0.97%) have an unusual time within their regime.

**C8. Mechanism of the regimes** (`generation_phase/`, same 10 000 instances):

- α = (0, 1) and P_u = 1→2→0 (2 edges) in all the instances: with equal influences the engine
  takes the first edge, which belongs to the initial cycle, and since the generator only adds
  edges between the new agent and an existing one, (1, 0) is never an edge. So, in the runs
  with empty S_set (all the long ones), the cost of the generation phase depends only on ζ,
  ε, tau and the initial opinions of the three agents of the cycle, and not directly on n.
- Short and empty: when the set-up phase acts (6160 runs), it clones an opinion until an
  endpoint of α crosses tau, which leaves it at distance of order ζ|x_u − x_v| from tau
  (median 1.6·10⁻⁴ in the short runs with non-empty S_set). The generation phase is then
  empty or short; the short ones perform a median of 837 iterations, and in 88% of them all
  the iterations but one apply S_(i) and P_u is cloned once.
- Long: tau already lies between x_u and x_v, so S_set is empty (all 3664 long runs; 3664 of
  the 3840 runs with empty S_set are long) and tau is well inside the interval (median 35%
  of |x_u − x_v| to the closest endpoint). 69% of the long runs never apply S_(i), and in 84%
  of them more than half of the iterations apply S_(ii) or S_(iii), each re-cloning x_v along
  P_u with λ ≈ 2.5·10⁻⁵. A cloning costs about ζ⁻¹ln(ζ|x_u − x_v|/λ) ≈ 3.3·10³
  communications at the median |x_u − x_v| = 0.70. The long run with the median COMM(S_gen)
  (t_820_88, n = 820) performs 561 iterations, all S_(iii), with 2.9·10³ communications per
  cloning: 561 · 2.9·10³ ≈ 1.63·10⁶. In every long run the clonings along P_u are at least
  98.5% of COMM(S_gen).

**C9. Levels of the cloning phase.**
L (number of BFS levels, counting the root) is between 3 and 7 in every run and grows slowly
with n (ρ = 0.55): median 4 for 10 ≤ n ≤ 60, 5 for 70 ≤ n ≤ 500 and 6 for 510 ≤ n ≤ 1000.
From n = 10 to n = 1000, the median of L goes from 3 to 6, the bound ζ⁻¹ln(2L/ε) + 1 on the
communications per agent grows by 6%, and the median of COMM(S_cln)/(n − 1) grows by 8%
(8.7·10³ → 9.4·10³). In every run COMM(S_cln)/(n − 1) is below the bound for its own L
(at most 89% of it; median 80%).

## 5. Comparison with the first run (set_mega_test_00)

| Number | set_mega_test_00 | set_mega_test_01 |
|---|---|---|
| tau | [0.449, 0.554] | [0.430, 0.556] |
| Spearman ρ(n, time) / ρ(n, comm) | 0.894 / 0.938 | 0.895 / 0.938 |
| Log-log slope comm (95% CI) | 1.009 [1.004, 1.011] | 1.009 [1.006, 1.011] |
| Best model comm (AIC) | a+b·n^k, k = 1.011 (linear ΔAIC 3.4) | a+b·n, b = 9592 (n^k: k = 1.003, ΔAIC 1.6) |
| ΔAIC comm n·log n / n² | 222.5 / 561.2 | 220.8 / 550.4 |
| Log-log slope time (95% CI) | 0.910 [0.902, 0.915] | 0.937 [0.930, 0.940] |
| Best model time | a+b·n^0.975, a = 0.026 s | a+b·n^0.982, a = 0.016 s |
| ΔAIC time linear / n·log n / n² | 6.5 / 156.0 / 443.2 | 3.5 / 163.6 / 460.2 |
| % of comm in copy_all (median) | 99.3 | 99.3 |
| COMM(S_cln)/(n−1), median n=10 → n=1000 | 8768 → 9412 | 8707 → 9431 |
| Time regression: R², β0, β1, β2, β3 | 0.994; 0.038 s; 0.191; 0.261; −0.17 ± 0.16 μs | 0.995; 0.025 s; 0.190; 0.258; 0.03 ± 0.15 μs |
| COMM(S_set) max / median | 30354 / 1403 | 26412 / 1458 |
| Regimes empty / short / long (%) | 11.2 / 51.7 / 37.2 | 10.9 / 52.4 / 36.6 |
| Median COMM(S_gen) short / long | 1.05·10⁴ / 1.63·10⁶ | 1.05·10⁴ / 1.63·10⁶ |
| Spearman ρ(n, COMM(S_gen)) in the long runs | 0.027, p = 0.096 (N = 3718) | **0.042, p = 0.010** (N = 3664) |
| χ² share of regimes vs n | p = 6.5·10⁻⁴ | p = 6·10⁻⁵ |
| Unusual runs within their regime | 115 (1.15%) | 97 (0.97%) |

For the first run, the mechanism of the regimes and the levels L came from an auxiliary
experiment on 150 separate graphs (not reproducible, n ≤ 200, never committed). For the
second run they come from the instrumented re-execution of the **same** 10 000 instances
(C8, C9):

| Number | 150 auxiliary graphs (before) | 10 000 instances (now) |
|---|---|---|
| Regimes empty / short / long (%) | 10 / 53 / 37 | 10.9 / 52.4 / 36.6 |
| \|P_u\| | 2 in all | 2 in all (always 1→2→0; α = (0,1), first edge of the initial cycle) |
| Long runs with empty S_set / runs with empty S_set that are long | all / 56 of 58 | 3664 of 3664 / 3664 of 3840 |
| Short: distance from tau to the closest endpoint (median) | 1.7·10⁻⁴ | 1.6·10⁻⁴ (short runs with non-empty S_set) |
| Short: iterations (median) | ≈ 760 | ≈ 840; in 88% all but one are S_(i) |
| Long: relative distance from tau to the closest endpoint (median) | 31% | 35% |
| Long: initial \|x_u − x_v\| (median); estimated cost per cloning | 0.67; 3.3·10³ | 0.70; 3.3·10³ |
| Long: example of the median run | ≈ 750 clonings × 2.5·10³ ≈ 1.4·10⁶ (did not multiply out) | t_820_88: 561 iterations, all S_(iii); 561 clonings × 2.9·10³ ≈ 1.63·10⁶ |
| Long: never apply S_(i) / more than half of the iterations clone along P_u | — | 69% / 84% |
| Long: share of COMM(S_gen) in the clonings along P_u | — | ≥ 98.5% (median 99.9%) |
| Levels L (counting the root) | median 4 (n ≤ 60), 5 (80–200) | 3–7; median 4 (10–60), 5 (70–500), 6 (510–1000); ρ(n, L) = 0.55 |
| COMM(S_cln)/(n−1) against the bound ζ⁻¹ln(2L/ε)+1 of its run | — | below it in 100%; max ratio 0.89 |

Differences that matter for the interpretation:

- **C3 holds, with a nuance:** the CI of the slope still excludes 1 ("almost linear", very
  slightly superlinear, consistent with the factor ln L), but now the AIC prefers a+b·n
  (a+b·n^k ties, with k = 1.003).
- **C6 is worded differently:** the extra cost of the long regime is no longer "independent
  of n" in the statistical sense (p = 0.01 over the 3664 long runs), but the effect is very
  small (ρ = 0.04, no monotone trend across fifths, Theil–Sen ≈ 1.7% of the cost per agent).
  It does not change the order of growth.
- "S_(iii) in most of the iterations" is no longer claimed in general: 69% of the long runs
  never apply S_(i), but in the others S_(i) can dominate the count. The thesis gives the
  proportions.
- The explanation of the factor ln L no longer says that it "cannot be told apart from a
  constant": L is measured in the 10 000 instances, and it is consistent with the slope
  slightly above 1.
- The number "8.8·10³ → 9.4·10³" in the previous version of the thesis was COMM(S_cln)/(n−1),
  not /n as the text said; the thesis now says it correctly.

## 6. Open questions / future work

1. **Vary the density at fixed n** (e.g. n = 500 with m = 1000, 2000, 5000…) to separate
   the effect of m from that of n (see C1).
2. ~~**Find what triggers the long regime.**~~ **Solved** (C8).
3. **Try larger n** (≥ 10⁴) to check that no n·log n term, invisible in the current range,
   appears.
4. ~~Compare against the theoretical bound of the algorithm.~~ **Done** for the cloning
   phase (C9).
