"""
Numbers of the thesis chapter Experimental Results.

Collects in one file every number that the chapter cites, with the same methodology as
complexity_analysis.py. The numbers that depend on the bootstrap (CIs of the log-log
slopes), the growth models and the count of unusual runs are read from the outputs of
complexity_analysis.py, so that there is a single source; everything else is recomputed
here, deterministically, from the report and from the instrumented re-execution of the
set-up and generation phases (generation_phase/instrument_generation.py).

Usage (from any folder):
    python3 data_analytics/thesis_numbers.py REPORT_CSV --results FOLDER \\
        [--generation-stats CSV] [--out MD]

    REPORT_CSV          experiment report (report_set_mega_test_*.csv)
    --results           output folder of complexity_analysis.py for the same report
    --generation-stats  generation_stats.csv written by generation_phase/instrument_generation.py
                        for the same instances
    --out               output Markdown file (default: FOLDER/thesis_numbers.md)

Numbers of the thesis (reproducible run set_mega_test_01):
    python3 data_analytics/thesis_numbers.py \\
        "data_analytics/report_set_mega_test_01_2026-12-07_00:37:32.csv" \\
        --results data_analytics/results_set_mega_test_01 \\
        --generation-stats data_analytics/generation_phase/set_mega_test_01/generation_stats.csv
"""
import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

EPS, ZETA = 1e-4, 1e-3  # precision of the experiment and influence of every edge
SHORT, LONG, EMPTY = "normal", "long build_tao phase", "no build_tao phase"

ap = argparse.ArgumentParser(description="Numbers of the thesis chapter Experimental Results")
ap.add_argument("csv", type=Path)
ap.add_argument("--results", type=Path, required=True)
ap.add_argument("--generation-stats", type=Path, default=None)
ap.add_argument("--out", type=Path, default=None)
args = ap.parse_args()

out_lines = []
P = out_lines.append

# ----------------------------------------------------------------------------
# Data (same preprocessing as complexity_analysis.py)
# ----------------------------------------------------------------------------
df = pd.read_csv(args.csv).rename(columns={"n_verte_graph": "n"})
df["total_comm"] = (df.build_alpha_communications + df.build_tao_communications
                    + df.copy_all_communications)
df["regime"] = np.select(
    [df.build_tao_communications == 0, df.build_tao_communications > 1e5],
    [EMPTY, LONG], default=SHORT)
slopes = pd.read_csv(args.results / "loglog_slopes.csv")
fits = pd.read_csv(args.results / "model_fits.csv")
outliers = pd.read_csv(args.results / "outliers.csv")

P(f"# Numbers of the chapter Experimental Results\n\nReport: `{args.csv.name}`; "
  f"results: `{args.results.name}/`"
  + (f"; generation phase: `{args.generation_stats.name}`" if args.generation_stats else "") + "\n")

# ----------------------------------------------------------------------------
# Setup
# ----------------------------------------------------------------------------
P("## Setup\n")
reps = df.groupby("n").size()
P(f"- Runs: {len(df)}; |V| = {df.n.min()}…{df.n.max()} ({df.n.nunique()} sizes), "
  f"{reps.min()}–{reps.max()} per size.")
P(f"- |E| = 4|V| − 9 in every run: {(df.n_edges_graph == 4 * df.n - 9).all()}.")
P(f"- tau ∈ [{df.tao.min():.3f}, {df.tao.max():.3f}] (exact: [{df.tao.min()}, {df.tao.max()}]).")
P(f"- Total computing time of the constructions: {df.execution_time.sum() / 3600:.2f} h "
  f"(mean {df.execution_time.mean():.2f} s per run).\n")

# ----------------------------------------------------------------------------
# Table experiments-summary
# ----------------------------------------------------------------------------
P("## Table table:experiments-summary\n")
P("| |V| | time median | time mean | COMM median | COMM mean |\n|---|---|---|---|---|")
for n in (10, 100, 500, 1000):
    g = df[df.n == n]
    P(f"| {n} | {g.execution_time.median():.3f} | {g.execution_time.mean():.3f} | "
      f"{g.total_comm.median():.3e} | {g.total_comm.mean():.3e} |")
skew_ok = all((g.execution_time.mean() > g.execution_time.median()) and
              (g.total_comm.mean() > g.total_comm.median()) for _, g in df.groupby("n"))
P(f"\nMean > median for every |V| (both metrics): {skew_ok}.\n")

# ----------------------------------------------------------------------------
# Kruskal-Wallis and Spearman
# ----------------------------------------------------------------------------
P("## Dependence on |V|\n")
for col in ("execution_time", "total_comm"):
    h, p = stats.kruskal(*[g[col].values for _, g in df.groupby("n")])
    rho, prho = stats.spearmanr(df.n, df[col])
    P(f"- {col}: Kruskal–Wallis H = {h:.1f} (df = {df.n.nunique() - 1}), p = {p:.3g} "
      f"(p = 0 in double precision means p < 1e-300); Spearman ρ = {rho:.3f} (p = {prho:.3g}).")
P("")

# ----------------------------------------------------------------------------
# Log-log slopes and growth models (from complexity_analysis.py)
# ----------------------------------------------------------------------------
P("## Order of growth\n")
for col in ("execution_time", "total_comm"):
    s = slopes[(slopes.metric == col) & (slopes.subset == "all")].iloc[0]
    P(f"### {col}\n\n- Log-log slope = {s.slope:.3f}, bootstrap 95% CI [{s.ci_low:.3f}, "
      f"{s.ci_high:.3f}], R² = {s.R2:.4f}. Does the CI exclude 1? "
      f"{not (round(s.ci_low, 3) <= 1 <= round(s.ci_high, 3))}.")
    P("\n| model | params | R² | ΔAIC |\n|---|---|---|---|")
    for r in fits[fits.metric == col].itertuples():
        P(f"| {r.model} | {r.params} | {r.R2:.4f} | {r.dAIC:.1f} |")
    P("")

# ----------------------------------------------------------------------------
# Where the cost comes from
# ----------------------------------------------------------------------------
P("## Where the cost comes from\n")
share = (df.copy_all_communications / df.total_comm).median()
P(f"- Median of COMM(S_cln)/COMM(S) = {100 * share:.1f}%.")
per_agent = df.copy_all_communications / (df.n - 1)
P(f"- Median of COMM(S_cln)/(|V|−1) (average of n_h over the agents h ≠ r): "
  f"|V|=10: {per_agent[df.n == 10].median():.4g}; |V|=1000: {per_agent[df.n == 1000].median():.4g}; "
  f"maximum over all runs: {per_agent.max():.4g}.")
P(f"  (For comparison, COMM(S_cln)/|V|: |V|=10: {(df.copy_all_communications / df.n)[df.n == 10].median():.4g}; "
  f"|V|=1000: {(df.copy_all_communications / df.n)[df.n == 1000].median():.4g}.)")
X = np.c_[np.ones(len(df)), df.copy_all_communications, df.build_tao_communications,
          df.build_alpha_communications]
y = df.execution_time.values
beta = np.linalg.lstsq(X, y, rcond=None)[0]
r2 = 1 - np.sum((y - X @ beta) ** 2) / np.sum((y - y.mean()) ** 2)
rng = np.random.default_rng(0)
boot = np.array([np.linalg.lstsq(X[i], y[i], rcond=None)[0]
                 for i in (rng.integers(0, len(df), len(df)) for _ in range(2000))])
se = boot.std(axis=0, ddof=1)
P(f"- time ≈ β0 + β1·COMM(S_cln) + β2·COMM(S_gen) + β3·COMM(S_set): R² = {r2:.3f}; "
  f"β0 = {beta[0]:.3f} s (±{se[0]:.4f}); β1 = {beta[1] * 1e6:.3f} μs (±{se[1] * 1e6:.4f}); "
  f"β2 = {beta[2] * 1e6:.3f} μs (±{se[2] * 1e6:.4f}); β3 = {beta[3] * 1e6:.3f} μs (±{se[3] * 1e6:.3f}) "
  "[± = bootstrap standard error, 2000 resamples of runs, seed 0].")
a = df.build_alpha_communications
P(f"- COMM(S_set): maximum {a.max()}, median (all runs) {a.median():.0f}, "
  f"median (non-empty S_set) {a[a > 0].median():.0f}.\n")

# ----------------------------------------------------------------------------
# Regimes
# ----------------------------------------------------------------------------
P("## Regimes of the generation phase (Table table:experiments-regimes)\n")
P("| regime | % | med COMM(S_set) | med COMM(S_gen) | med time (s) | med COMM(S) |\n|---|---|---|---|---|---|")
for reg, lab in ((EMPTY, "empty"), (SHORT, "short"), (LONG, "long")):
    g = df[df.regime == reg]
    P(f"| {lab} | {100 * len(g) / len(df):.1f} | {g.build_alpha_communications.median():.0f} | "
      f"{g.build_tao_communications.median():.4g} | {g.execution_time.median():.2f} | {g.total_comm.median():.4g} |")
short = df[df.regime == SHORT].build_tao_communications
long_ = df[df.regime == LONG]
P(f"\n- Short: COMM(S_gen) between {short.min()} and {short.max()} (median {short.median():.4g}; "
  f"quartiles {short.quantile(.25):.4g}–{short.quantile(.75):.4g}).")
P(f"- Long: COMM(S_gen) between {long_.build_tao_communications.min()} and {long_.build_tao_communications.max()} "
  f"(median {long_.build_tao_communications.median():.4g}); ratio of medians long/short = "
  f"{long_.build_tao_communications.median() / short.median():.0f}.")
lt = np.log10(df.build_tao_communications[df.build_tao_communications > 0])
P(f"- Runs with 3·10⁴ < COMM(S_gen) ≤ 3·10⁵ (between the bands): "
  f"{((lt > math.log10(3e4)) & (lt <= math.log10(3e5))).sum()}.")
P(f"- Long runs with empty S_set: {(long_.build_alpha_communications == 0).sum()} of {len(long_)}.")
rho, p = stats.spearmanr(long_.n, long_.build_tao_communications)
P(f"- Spearman ρ(|V|, COMM(S_gen)) over the {len(long_)} long runs: ρ = {rho:.3f}, p = {p:.2g}.")
fifths = pd.cut(df.n, 5)
long_by_fifth = long_.groupby(fifths[long_.index], observed=False).build_tao_communications.median()
P(f"- Median COMM(S_gen) of the long runs in each fifth of the range of |V|: "
  + "; ".join(f"{iv}: {m:.3g}" for iv, m in long_by_fifth.items())
  + f" (between {long_by_fifth.min():.3g} and {long_by_fifth.max():.3g}).")
ts = stats.theilslopes(long_.build_tao_communications, long_.n)[0]
P(f"- Theil–Sen slope of COMM(S_gen) on |V| over the long runs: {ts:.0f} communications per "
  f"agent ({100 * ts / per_agent[df.n == 1000].median():.1f}% of the median COMM(S_cln)/(|V|−1) "
  "at |V| = 1000).")
chi = stats.chi2_contingency(pd.crosstab(fifths, df.regime))
P(f"- Share of the regimes vs |V| (5 ranges): χ² = {chi[0]:.1f}, df = {chi[2]}, p = {chi[1]:.2g}.")
by5 = pd.crosstab(fifths, df.regime, normalize="index") * 100
P("\n" + by5.round(1).to_string() + "\n")
n_out = int(outliers.outlier_in_regime.sum())
P(f"- Runs with an unusual time within their regime: {n_out} ({100 * n_out / len(df):.2f}%).\n")

# ----------------------------------------------------------------------------
# Instrumented re-execution (set-up and generation phases) on the same instances
# ----------------------------------------------------------------------------
if args.generation_stats is not None:
    d = pd.read_csv(args.generation_stats)
    d["gen_comm"] = d["gen_comm"].fillna(0)
    d["regime"] = pd.cut(d.gen_comm, [-1, 0, 1e5, float("inf")], labels=["empty", "short", "long"])
    d["delta0"] = (d.xu - d.xv).abs()
    d["dist_tao"] = pd.concat([(d.xu - d.tao).abs(), (d.xv - d.tao).abs()], axis=1).min(axis=1)
    d["dist_tao_rel"] = d.dist_tao / d.delta0
    d["comm_per_cloning"] = d.path_comm / d.path_calls
    P("## Instrumented re-execution (S_set and S_gen) on the same instances\n")
    P(f"- Rows: {len(d)}; edge alpha: {d.groupby(['u', 'v']).size().to_dict()}; "
      f"P_u: {d.path_nodes.value_counts().to_dict()}; |P_u|: {d.path_len.value_counts().to_dict()}.")
    P(f"- λ of S_λ: {d.lambda_path.dropna().unique()}.")
    P(f"- Root r of S_cln: {d.root.value_counts().to_dict()}.")
    P(f"- Regimes: {d.regime.value_counts().sort_index().to_dict()}.")
    P("\nNon-empty S_set by regime:\n\n" + pd.crosstab(d.regime, d.set_nonempty).to_string() + "\n")
    empty_set = d[~d.set_nonempty]
    P(f"- Non-empty S_set: {d.set_nonempty.sum()} runs; their regimes: "
      f"{d[d.set_nonempty].regime.value_counts().sort_index().to_dict()}.")
    P(f"- Empty S_set: {len(empty_set)} runs, of which long: {(empty_set.regime == 'long').sum()}.")
    cols = ["delta0", "dist_tao", "dist_tao_rel", "iters", "op_iii", "op_i", "op_ii", "path_calls",
            "comm_per_cloning", "path_comm", "direct_comm", "gen_comm"]
    P("\nMedians by regime:\n\n" + d.groupby("regime", observed=False)[cols].median().T.to_string() + "\n")

    sh = d[d.regime == "short"]
    P(f"- Short runs (all): median distance from tau to the closest endpoint {sh.dist_tao.median():.3g}; "
      f"iterations {sh.iters.median():.0f} (S_(i): {sh.op_i.median():.0f}); clonings of P_u "
      f"{sh.path_calls.median():.0f}; median ζ|x_u − x_v| {ZETA * sh.delta0.median():.3g}.")
    shs = sh[sh.set_nonempty]
    one_cloning = (shs.op_i == shs.iters - 1) & (shs.path_calls == 1)
    P(f"- Short runs with non-empty S_set ({len(shs)}): median distance from tau to the closest "
      f"endpoint {shs.dist_tao.median():.3g}; median ζ|x_u − x_v| {ZETA * shs.delta0.median():.3g}; "
      f"median iterations {shs.iters.median():.0f}; all the iterations but one apply S_(i) and P_u "
      f"is cloned once in {100 * one_cloning.mean():.1f}% of them.")

    lg = d[d.regime == "long"].sort_values("gen_comm").reset_index(drop=True)
    P(f"- Long runs: median relative distance from tau to the closest endpoint "
      f"{lg.dist_tao_rel.median():.3f}; never apply S_(i): {100 * (lg.op_i == 0).mean():.1f}%; "
      f"more than half of the iterations apply S_(ii) or S_(iii) (and clone P_u): "
      f"{100 * ((lg.op_ii + lg.op_iii) > lg.iters / 2).mean():.1f}%; S_(iii) in more than half "
      f"of the iterations: {100 * (lg.op_iii > lg.iters / 2).mean():.0f}%.")
    frac = lg.path_comm / lg.gen_comm
    P(f"- Long runs: share of COMM(S_gen) due to the clonings along P_u: minimum "
      f"{100 * frac.min():.1f}%, median {100 * frac.median():.1f}%.")
    rho_d, p_d = stats.spearmanr(lg.n, lg.delta0)
    P(f"- Long runs: Spearman ρ(|V|, |x_u − x_v|) = {rho_d:.3f} (p = {p_d:.2g}).")
    med = lg.iloc[len(lg) // 2]
    P(f"- Long run with the median COMM(S_gen) ({med.file}, |V| = {med.n}): "
      f"COMM(S_gen) = {med.gen_comm:.0f}; iterations = {med.iters:.0f} "
      f"(S_(iii): {med.op_iii:.0f}, S_(i): {med.op_i:.0f}, S_(ii): {med.op_ii:.0f}); clonings of P_u = "
      f"{med.path_calls:.0f}, with {med.comm_per_cloning:.0f} communications on average "
      f"(total {med.path_comm:.0f}, {100 * med.path_comm / med.gen_comm:.1f}% of COMM(S_gen)); "
      f"|x_u − x_v| = {med.delta0:.3f}; relative distance from tau to the closest endpoint = "
      f"{med.dist_tao_rel:.3f}.")
    lam = d.lambda_path.dropna().iloc[0]
    dl = lg.delta0.median()
    P(f"- Bound per cloning ζ⁻¹ ln(ζ|x_u − x_v|/λ) with |x_u − x_v| = {dl:.2f} (median of the "
      f"long runs): {math.log(ZETA * dl / lam) / ZETA:.4g} communications per edge of P_u.")
    P(f"- Final distance |y_r − tau| / ε (median) = {(d.dist_root_tao / EPS).median():.3f}; "
      f"λ of S_cln ∈ [{d.lambda_cln.min():.3g}, {d.lambda_cln.max():.3g}].")

    L = d.bfs_levels
    P(f"\n### Levels L of the BFS tree of S_cln (counting the root)\n\n- All runs: min {L.min()}, "
      f"median {L.median():.0f}, max {L.max()}.")
    for lo_, hi_ in [(10, 60), (70, 200), (210, 500), (510, 1000)]:
        s = L[(d.n >= lo_) & (d.n <= hi_)]
        P(f"- {lo_} ≤ |V| ≤ {hi_}: median {s.median():.0f}, range {s.min()}–{s.max()}, "
          f"distribution {s.value_counts().sort_index().to_dict()}.")
    medL = d.groupby("n").bfs_levels.median()
    P(f"- Median of L by |V|: it changes at |V| = "
      f"{[int(n) for n, a_, b_ in zip(medL.index[1:], medL.values[:-1], medL.values[1:]) if a_ != b_]}; "
      f"values {[float(v) for v in sorted(medL.unique())]}.")
    P(f"- Spearman ρ(|V|, L) = {stats.spearmanr(d.n, L)[0]:.3f}.")
    bound_of = lambda levels: np.log(2 * np.asarray(levels) / EPS) / ZETA + 1
    for Lv in sorted(L.unique()):
        P(f"- Bound n_h ≤ ζ⁻¹ ln(2L/ε) + 1 with L = {Lv}: {bound_of(Lv):.4g}.")
    L10, L1000 = medL.loc[10], medL.loc[1000]
    P(f"- From |V| = 10 to |V| = 1000: median L {L10:.0f} → {L1000:.0f}; the bound grows by "
      f"{100 * (bound_of(L1000) / bound_of(L10) - 1):.1f}%; the median COMM(S_cln)/(|V|−1) grows by "
      f"{100 * (per_agent[df.n == 1000].median() / per_agent[df.n == 10].median() - 1):.1f}%.")
    # bound of each run vs its observed cost per agent
    rep = df.set_index(["n", "n_file"])
    key = list(zip(d.n, d.n_file))
    obs = rep.loc[key, "copy_all_communications"].values / (d.n.values - 1)
    bound = bound_of(d.bfs_levels.values)
    P(f"- COMM(S_cln)/(|V|−1) ≤ the bound of its own run in {(obs <= bound).mean() * 100:.1f}% "
      f"of the runs; ratio observed/bound: median {np.median(obs / bound):.3f}, "
      f"max {np.max(obs / bound):.3f}.")

text = "\n".join(out_lines)
out = args.out if args.out is not None else args.results / "thesis_numbers.md"
out.write_text(text, encoding="utf-8")
print(text)
print(f"\n-> {out}")
