# Data analytics

Raw results and analysis of the experiment presented in the thesis (chapter *Experimental
Results*): the reproducible run **set_mega_test_01** (10 000 graphs, $n = 10, 20, \dots, 1000$,
100 graphs per size, graph generator seeded with 123). The analysis decisions, the
reproducibility checks and the conclusions are in
[`DECISIONS_AND_CONCLUSIONS.md`](DECISIONS_AND_CONCLUSIONS.md).

## Contents

| Path | Content |
|---|---|
| `report_set_mega_test_01_2026-12-07_00:37:32.csv` | Raw results: one row per graph (columns in the main README) |
| `complexity_analysis.py` | Statistical analysis of a report: central tendency, Kruskal–Wallis, Spearman, regimes, outliers, log-log slopes with bootstrap CIs, AIC model comparison, figures |
| `results_set_mega_test_01/` | Output of `complexity_analysis.py` for the report above, plus `thesis_numbers.md` |
| `thesis_numbers.py` | Computes every number that the thesis chapter cites (`results_set_mega_test_01/thesis_numbers.md`) |
| `generation_phase/instrument_generation.py` | Instrumented re-execution of the set-up and generation phases on the same 10 000 graphs; records α, $P_u$, the operations of the generation phase and the number of levels $L$ of the BFS tree of the cloning phase, and checks every row against the report |
| `generation_phase/summarize_regimes.py` | Summary of that output by regime |
| `generation_phase/set_mega_test_01/` | `generation_stats.csv` (10 000 rows) and `regime_summary.md` |

### Files in `results_set_mega_test_01/`

| File | Content |
|---|---|
| `report.md` | Text summary of the analysis |
| `summary_by_n.csv` | Mean, median, 10% trimmed mean, std, IQR, MAD, CV, min, max and skewness of the execution time and of the total communications, for each $n$; share of long runs |
| `loglog_slopes.csv` | Log-log slope of the median per $n$, with its bootstrap 95% CI, for all runs and for each regime |
| `model_fits.csv` | Growth models fitted to the median per $n$, with $R^2$, AIC and ΔAIC |
| `outliers.csv` | Runs flagged by any outlier criterion, with the flags |
| `fig_*.png` | Figures (scatter, box plots, normalized histograms, `build_tao` communications) |
| `thesis_numbers.md` | Output of `thesis_numbers.py` |

### Columns of `generation_phase/set_mega_test_01/generation_stats.csv`

| Column | Meaning |
|---|---|
| `file`, `n`, `n_file` | Graph file, number of agents $\lvert V\rvert$ and index of the graph within its size |
| `tao`, `tao_run` | Target opinion $\tau$ (as passed to the generation phase, and as set by the run) |
| `set_nonempty` | `True` if the set-up phase ($S_{\mathrm{set}}$, `build_alpha`) did something |
| `u`, `v` | The edge $\alpha = (u, v)$ |
| `path_nodes`, `path_len` | Nodes and number of edges of the path $P_u$ ($v \rightsquigarrow u$) |
| `xu`, `xv` | Opinions of $u$ and $v$ when the generation phase starts |
| `lambda_path` | Precision $\lambda$ used to clone $x_v$ along $P_u$ |
| `iters` | Iterations of the generation loop |
| `op_i`, `op_ii`, `op_iii` | Times that the operations $S_{(i)}$, $S_{(ii)}$ and $S_{(iii)}$ were applied |
| `path_calls`, `path_comm` | Clonings along $P_u$ and their communications |
| `direct_comm` | Communications of the edges $(u, v)$ and $(w, u)$ |
| `gen_comm` | $\mathrm{COMM}(S_{\mathrm{gen}})$ = `path_comm` + `direct_comm` |
| `build_alpha_comm`, `build_tao_comm` | Communications of the set-up and generation phases, as returned by the engine |
| `root` | Root $r$ of the cloning phase |
| `bfs_levels` | Number of levels $L$ of the BFS tree of the cloning phase, counting the root |
| `lambda_cln`, `dist_root_tao` | Radius passed to the cloning phase, and $\lvert y_r - \tau \rvert$ |

The counters of the generation phase are empty in the runs where the engine did not run it.
The cloning phase is not simulated in this re-execution (only its BFS tree is computed), so
there is no `copy_all_comm` column: its communications are in the report.

`generation_stats.csv` was written on 2026-12-07 by an earlier version of
`instrument_generation.py` that differed only in the language of the code and in three
column names (`a`, `b` and `sync`, now `op_i`, `op_ii` and `op_iii`); the columns were renamed
and every value was kept. That run matched the report in all 10 000 rows, and the current
script gives identical rows (checked on the 300 instances with $n = 10, 20, 30$).

## How to reproduce the results

From the repository root, with Python 3 and `numpy`, `pandas`, `scipy` and `matplotlib`:

```bash
REPORT="data_analytics/report_set_mega_test_01_2026-12-07_00:37:32.csv"

# 1. analysis of the report -> data_analytics/results_set_mega_test_01/ (about 5 min)
python3 data_analytics/complexity_analysis.py "$REPORT"

# 2. instrumented re-execution of the set-up and generation phases (needs the graphs,
#    see below; 2 h 42 min with 4 processes). It checks every row against the report.
python3 data_analytics/generation_phase/instrument_generation.py \
    --graphs data/generated-graphs/set_mega_test_01 --report "$REPORT" \
    --output data_analytics/generation_phase/set_mega_test_01/generation_stats.csv --processes 4
python3 data_analytics/generation_phase/summarize_regimes.py \
    data_analytics/generation_phase/set_mega_test_01/generation_stats.csv

# 3. every number of the thesis chapter -> results_set_mega_test_01/thesis_numbers.md
python3 data_analytics/thesis_numbers.py "$REPORT" \
    --results data_analytics/results_set_mega_test_01 \
    --generation-stats data_analytics/generation_phase/set_mega_test_01/generation_stats.csv
```

`complexity_analysis.py --thesis-figures FOLDER` also writes the three figures of the thesis
(`fig_dispersion_total_comm.png`, `fig_dispersion_execution_time.png` and
`fig_build_tao_communications.png`) to `FOLDER`.

The graphs are not stored in the repository. Step 1 of `run_experiment.sh`
(`tools/graph_generation/run_generate_set_test.sh`) regenerates them in
`data/generated-graphs/set_mega_test_01/`, identical to the ones used in the experiment
(fixed seed 123; same compiler, GCC). The construction makes no random choices, so running
step 2 of `run_experiment.sh` again gives the same communications as the report (step 2
above checks this for the set-up and generation phases); the execution times depend on the
computer and its load.
