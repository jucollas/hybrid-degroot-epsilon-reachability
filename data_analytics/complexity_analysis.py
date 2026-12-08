"""
Statistical analysis of an experiment report: number of agents n vs execution time and vs
total communications.

Usage (from any folder):
    python3 data_analytics/complexity_analysis.py [REPORT_CSV] [--out FOLDER] [--thesis-figures FOLDER]

    REPORT_CSV        experiment report (default: the report_*.csv in this folder)
    --out             output folder (default: results_<set> next to this script, where <set>
                      is taken from the report name, e.g. results_set_mega_test_01)
    --thesis-figures  also write the three figures of the thesis (same file names as in the
                      thesis, thesis notation, no titles) to this folder. Use it only with
                      the report that the thesis presents.

Analysis presented in the thesis (reproducible run set_mega_test_01):
    python3 data_analytics/complexity_analysis.py \\
        "data_analytics/report_set_mega_test_01_2026-12-07_00:37:32.csv"

Writes to the output folder:
    - summary_by_n.csv     central tendency and dispersion for each n
    - outliers.csv         runs flagged as outliers (and by which criterion)
    - loglog_slopes.csv    log-log slope of the median per n, with bootstrap 95% CI
    - model_fits.csv       comparison of growth models (AIC, R^2)
    - fig_*.png            figures
    - report.md            text summary

The analysis decisions (which columns are used and why) and the conclusions are documented
in DECISIONS_AND_CONCLUSIONS.md. The thesis numbers that are not in report.md are computed
by thesis_numbers.py.
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats, optimize

HERE = Path(__file__).resolve().parent
_ap = argparse.ArgumentParser(description="Experimental complexity analysis")
_ap.add_argument("csv", nargs="?", type=Path, default=None)
_ap.add_argument("--out", type=Path, default=None)
_ap.add_argument("--thesis-figures", type=Path, default=None)
ARGS = _ap.parse_args()
CSV = ARGS.csv if ARGS.csv is not None else next(HERE.glob("report_*.csv"))
_set_name = re.match(r"report_(.+?)_\d{4}-\d{2}-\d{2}", CSV.name)
OUT = ARGS.out if ARGS.out is not None else HERE / f"results_{_set_name.group(1) if _set_name else CSV.stem}"
OUT.mkdir(parents=True, exist_ok=True)

RNG = np.random.default_rng(0)
N_BOOT = 2000
C_BLUE, C_ORANGE, C_AQUA, C_INK, C_MUTED = "#2a78d6", "#eb6834", "#1baf7a", "#0b0b0b", "#8a8984"
SHORT, LONG, EMPTY = "normal", "long build_tao phase", "no build_tao phase"
REGIME_COLORS = {SHORT: C_BLUE, LONG: C_ORANGE, EMPTY: C_AQUA}

plt.rcParams.update({
    "figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.8,
    "axes.edgecolor": C_MUTED, "axes.labelcolor": C_INK, "font.size": 10,
    "lines.linewidth": 2,
})


def md_table(frame: pd.DataFrame, index=True) -> str:
    """Markdown table without depending on 'tabulate'."""
    f = frame.reset_index() if index else frame
    fmt = lambda v: f"{v:.4g}" if isinstance(v, (float, np.floating)) else str(v)
    lines = ["| " + " | ".join(map(str, f.columns)) + " |",
             "|" + "---|" * len(f.columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in f.itertuples(index=False)]
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# 1. Loading and derived variables
# ----------------------------------------------------------------------------
df = pd.read_csv(CSV).rename(columns={"n_verte_graph": "n"})
df["total_comm"] = (df.build_alpha_communications + df.build_tao_communications
                    + df.copy_all_communications)
# The *_steps columns (time steps per phase) behave erratically and are not part of the
# analysis: only the communications per phase are used.
df = df.drop(columns=[c for c in df.columns if c.endswith("_steps")])
# Regimes defined by the communications of the build_tao phase.
df["regime"] = np.select(
    [df.build_tao_communications == 0, df.build_tao_communications > 1e5],
    [EMPTY, LONG], default=SHORT)

METRICS = {"execution_time": "Execution time (s)",
           "total_comm": "Total communications"}
# Note: the `tao` column (consensus target, midpoint between the minimum and the maximum
# opinion) is NOT used in this analysis: it is not the variable evaluated here.
# The regimes are defined by `build_tao_communications` (communications of one phase of
# the algorithm), not by the value of tao.
df = df.drop(columns=["tao"])
report = []
P = report.append

P(f"# Experimental complexity analysis\n\nFile: `{CSV.name}`: {len(df)} runs, "
  f"{df.n.nunique()} graph sizes (n = {df.n.min()}…{df.n.max()}), "
  f"{df.groupby('n').size().min()} repetitions per size.\n")

slope_m, icpt_m, r_m, *_ = stats.linregress(df.n, df.n_edges_graph)
P("## 0. Caveat about the experimental design\n")
P(f"The number of edges is an exact function of n: m = {slope_m:.2f}·n {icpt_m:+.2f} "
  f"(R² = {r_m**2:.6f}). Therefore **n and m are perfectly collinear**: with these data the "
  "effect of n cannot be separated from that of m. Any conclusion of the form "
  "\"O(n)\" is equally \"O(m)\" or \"O(n+m)\". Estimating the dependence on m separately "
  "needs experiments that vary the density at fixed n.\n")

# ----------------------------------------------------------------------------
# 2. Central tendency and dispersion by n
# ----------------------------------------------------------------------------
def summary(s: pd.Series) -> pd.Series:
    q1, q3 = s.quantile([0.25, 0.75])
    return pd.Series({
        "mean": s.mean(), "median": s.median(),
        "trimmed_mean_10": stats.trim_mean(s, 0.10),
        "std": s.std(), "IQR": q3 - q1, "MAD": stats.median_abs_deviation(s),
        "CV": s.std() / s.mean(), "min": s.min(), "max": s.max(),
        "skewness": stats.skew(s),
    })

rows = []
for col in METRICS:
    t = df.groupby("n")[col].apply(summary).unstack()
    t.columns = [f"{col}__{c}" for c in t.columns]
    rows.append(t)
by_n = pd.concat(rows, axis=1)
by_n["share_long_regime"] = df.groupby("n").regime.apply(lambda s: (s == LONG).mean())
by_n.to_csv(OUT / "summary_by_n.csv")

P("## 1. Central tendency and dispersion\n")
for col, label in METRICS.items():
    s = df[col]
    P(f"**{label}** (all runs): mean = {s.mean():.4g}, median = {s.median():.4g}, "
      f"std = {s.std():.4g}, skewness = {stats.skew(s):.2f}.\n")
    sel = by_n.loc[[10, 100, 500, 1000],
                   [f"{col}__mean", f"{col}__median", f"{col}__trimmed_mean_10",
                    f"{col}__CV", f"{col}__skewness"]]
    sel.columns = ["mean", "median", "10% trimmed mean", "CV", "skewness"]
    P(md_table(sel) + "\n")
skewed_everywhere = all((g[col].mean() > g[col].median())
                        for col in METRICS for _, g in df.groupby("n"))
P(f"Mean > median for every n and both metrics: {skewed_everywhere}. A positive skew means a "
  "tail of expensive runs, so the **median** (or the trimmed mean) is the recommended "
  "measure of central tendency to estimate the complexity.\n")

for col, label in METRICS.items():
    h, p = stats.kruskal(*[g[col].values for _, g in df.groupby("n")])
    rho, prho = stats.spearmanr(df.n, df[col])
    P(f"- {label}: Kruskal–Wallis H = {h:.1f}, p = {p:.2g}; Spearman ρ(n, ·) = {rho:.3f} (p = {prho:.2g}).")
P("")

# ----------------------------------------------------------------------------
# 3. Regimes (mixture) and outliers
# ----------------------------------------------------------------------------
P("## 2. Outliers\n")
reg_tab = df.groupby("regime").agg(
    runs=("n", "size"),
    alpha_comm_median=("build_alpha_communications", "median"),
    tao_comm_median=("build_tao_communications", "median"),
    copy_comm_median=("copy_all_communications", "median"),
    time_median=("execution_time", "median"),
    comm_median=("total_comm", "median"))
reg_tab["percent"] = 100 * reg_tab.runs / len(df)
P("### 2.1 The runs form three regimes, not isolated \"outliers\"\n")
P(md_table(reg_tab) + "\n")
chi_p = stats.chi2_contingency(pd.crosstab(pd.cut(df.n, 5), df.regime))[1]
long_runs = df[df.regime == LONG]
rho_long, p_long = stats.spearmanr(long_runs.n, long_runs.build_tao_communications)
ratio = long_runs.build_tao_communications.median() / df[df.regime == SHORT].build_tao_communications.median()
P(f"- In the long regime, `build_alpha_communications` is at most "
  f"{long_runs.build_alpha_communications.max()} and `build_tao_communications` is between "
  f"{long_runs.build_tao_communications.min():.3g} and {long_runs.build_tao_communications.max():.3g} "
  f"(median {ratio:.0f}× that of the normal regime). It happens in {100*len(long_runs)/len(df):.0f}% "
  f"of the runs, and for {long_runs.n.nunique()} of the {df.n.nunique()} graph sizes.")
P(f"- Association of its cost with n: Spearman ρ(n, build_tao_communications) = {rho_long:.3f}, "
  f"p = {p_long:.2g}.")
P(f"- Association of the share of each regime with n (5 ranges of n): χ² p = {chi_p:.2g}.")
P("- Recommendation: do not remove these runs; they are real behaviour of the algorithm. "
  "Report the complexity per regime and overall. The mechanism behind the regimes is "
  "analysed in `generation_phase/`.\n")

def flag(g, col):
    q1, q3 = g[col].quantile([0.25, 0.75]); iqr = q3 - q1
    med = g[col].median(); mad = stats.median_abs_deviation(g[col], scale="normal")
    z = (np.abs(g[col] - med) / mad) > 3.5 if mad > 0 else pd.Series(False, index=g.index)
    return pd.DataFrame({
        f"{col}_IQR": (g[col] < q1 - 1.5 * iqr) | (g[col] > q3 + 1.5 * iqr),
        f"{col}_robust_z": z,
    }, index=g.index)

flags = pd.concat([pd.concat([flag(g, c) for c in METRICS], axis=1)
                   for _, g in df.groupby("n")]).loc[df.index]
P("### 2.2 Classical detection within each n (1.5× IQR rule and robust MAD z > 3.5)\n")
P("| Criterion | Flagged runs | % |\n|---|---:|---:|")
for c in flags.columns:
    P(f"| {c} | {flags[c].sum()} | {100*flags[c].mean():.1f} |")

df["resid_log_time"] = np.nan
for reg, g in df.groupby("regime"):
    b = np.polyfit(np.log(g.n), np.log(g.execution_time), 1)
    df.loc[g.index, "resid_log_time"] = np.log(g.execution_time) - np.polyval(b, np.log(g.n))
mad_r = df.groupby("regime").resid_log_time.transform(
    lambda r: stats.median_abs_deviation(r, scale="normal"))
df["outlier_in_regime"] = (df.resid_log_time.abs() / mad_r) > 3.5
P(f"\nAfter separating by regime and removing the trend in n, only **{df.outlier_in_regime.sum()}** "
  f"runs ({100*df.outlier_in_regime.mean():.2f}%) have an unusual time "
  "(|robust z| > 3.5 of the log-log residual). These are candidates for measurement noise.\n")
out = pd.concat([df, flags], axis=1)
out[out[list(flags.columns) + ["outlier_in_regime"]].any(axis=1)].to_csv(OUT / "outliers.csv", index=False)

# ----------------------------------------------------------------------------
# 4. Complexity estimation
# ----------------------------------------------------------------------------
P("## 3. Experimental estimation of the complexity\n")
MODELS = {
    "a + b·n":        lambda n, a, b: a + b * n,
    "a + b·n·log n":  lambda n, a, b: a + b * n * np.log(n),
    "a + b·n²":       lambda n, a, b: a + b * n ** 2,
    "a + b·n^k":      lambda n, a, b, k: a + b * n ** k,
}

def fit_models(x, y):
    res = []
    for name, f in MODELS.items():
        p0 = [y.min(), (y.max() - y.min()) / x.max()] + ([1.0] if "k" in name else [])
        try:
            p, _ = optimize.curve_fit(f, x, y, p0=p0, maxfev=20000)
        except RuntimeError:
            continue
        rss = np.sum((y - f(x, *p)) ** 2); k = len(p); nobs = len(y)
        res.append({"model": name, "params": ", ".join(f"{v:.4g}" for v in p),
                    "R2": 1 - rss / np.sum((y - y.mean()) ** 2),
                    "AIC": nobs * np.log(rss / nobs) + 2 * k})
    r = pd.DataFrame(res).sort_values("AIC")
    r["dAIC"] = r.AIC - r.AIC.min()
    return r

def boot_loglog_slope(d, col):
    """Bootstrap CI of the log-log slope, resampling runs within each n."""
    groups = [g[col].values for _, g in d.groupby("n")]
    ns = np.log(np.array(sorted(d.n.unique()), dtype=float))
    slopes = np.empty(N_BOOT)
    for i in range(N_BOOT):
        meds = [np.median(RNG.choice(v, len(v))) for v in groups]
        slopes[i] = np.polyfit(ns, np.log(meds), 1)[0]
    return np.percentile(slopes, [2.5, 97.5])

all_fits, all_slopes = [], []
for col, label in METRICS.items():
    P(f"### {label}\n")
    P("| Subset | log-log slope (median per n) | bootstrap 95% CI | R² |\n|---|---:|---:|---:|")
    for name, d in [("all", df)] + [(r, g) for r, g in df.groupby("regime")]:
        med = d.groupby("n")[col].median()
        r = stats.linregress(np.log(med.index.values.astype(float)), np.log(med.values))
        lo, hi = boot_loglog_slope(d, col)
        P(f"| {name} | {r.slope:.3f} | [{lo:.3f}, {hi:.3f}] | {r.rvalue**2:.4f} |")
        all_slopes.append({"metric": col, "subset": name, "slope": r.slope,
                           "ci_low": lo, "ci_high": hi, "R2": r.rvalue**2})
    med = df.groupby("n")[col].median()
    fits = fit_models(med.index.values.astype(float), med.values)
    fits.insert(0, "metric", col)
    all_fits.append(fits)
    P("\nModels fitted to the median per n (lower AIC = better; dAIC > 10 = strong evidence against):\n")
    P(md_table(fits[["model", "params", "R2", "dAIC"]], index=False) + "\n")
pd.concat(all_fits).to_csv(OUT / "model_fits.csv", index=False)
pd.DataFrame(all_slopes).to_csv(OUT / "loglog_slopes.csv", index=False)

X = np.c_[np.ones(len(df)), df.copy_all_communications, df.build_tao_communications, df.build_alpha_communications]
beta, *_ = np.linalg.lstsq(X, df.execution_time, rcond=None)
r2 = 1 - np.sum((df.execution_time - X @ beta) ** 2) / np.sum((df.execution_time - df.execution_time.mean()) ** 2)
share = (df.copy_all_communications / df.total_comm).median()
P("### Components of the cost\n")
P(f"- `copy_all_communications` is, in the median, {100*share:.1f}% of the total "
  "communications; it is the term that grows with n.")
P(f"- A linear model time ≈ c₀ + c₁·copy_all_comm + c₂·build_tao_comm + c₃·build_alpha_comm explains "
  f"R² = {r2:.3f} of the time: the time is essentially proportional to the number of communications "
  f"(c₀ = {beta[0]:.3g} s, c₁ = {beta[1]:.3g} s/communication, c₂ = {beta[2]:.3g} s/build_tao communication).\n")

# ----------------------------------------------------------------------------
# 5. Figures
# ----------------------------------------------------------------------------
def scatter_with_median(ax, col, label, log=False):
    for reg, c in REGIME_COLORS.items():
        g = df[df.regime == reg]
        jitter = RNG.uniform(-3, 3, len(g))
        ax.scatter(g.n + jitter, g[col], s=6, alpha=0.25, color=c, label=reg, linewidths=0)
    med = df.groupby("n")[col].median(); mean = df.groupby("n")[col].mean()
    ax.plot(med.index, med.values, color=C_INK, label="median")
    ax.plot(mean.index, mean.values, color=C_INK, ls="--", lw=1.5, label="mean")
    ax.set_xlabel("n (vertices)"); ax.set_ylabel(label)
    if log:
        ax.set_xscale("log"); ax.set_yscale("log")
    leg = ax.legend(markerscale=3, frameon=False, fontsize=8)
    for lh in leg.legend_handles:
        lh.set_alpha(1)

for col, label in METRICS.items():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    scatter_with_median(axes[0], col, label)
    axes[0].set_title(f"{label} vs n")
    scatter_with_median(axes[1], col, label, log=True)
    axes[1].set_title("Log-log scale (slope ≈ exponent of n)")
    fig.tight_layout(); fig.savefig(OUT / f"fig_dispersion_{col}.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 4.5))
    ns = sorted(df.n.unique())[::5]
    ax.boxplot([df.loc[df.n == k, col] for k in ns], positions=ns, widths=25,
               flierprops=dict(marker="o", markersize=3, markerfacecolor=C_ORANGE, markeredgewidth=0),
               medianprops=dict(color=C_BLUE, lw=2), manage_ticks=False)
    ax.set_xlabel("n (vertices)"); ax.set_ylabel(label)
    ax.set_title(f"Distribution of {label.lower()} by n (every 50 vertices)")
    fig.tight_layout(); fig.savefig(OUT / f"fig_boxplot_{col}.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    norm = df[col] / df.groupby("n")[col].transform("median")
    bins = np.logspace(np.log10(norm.min()), np.log10(norm.max()), 80)
    for reg, c in REGIME_COLORS.items():
        ax.hist(norm[df.regime == reg], bins=bins, color=c, alpha=0.6, label=reg)
    ax.set_xscale("log")
    ax.set_xlabel(f"{label} / median for its n (log scale)"); ax.set_ylabel("runs")
    ax.set_title("Distribution normalized by graph size")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / f"fig_hist_normalized_{col}.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
ax.scatter(df.n, df.build_tao_communications + 1, s=6, alpha=0.25, color=C_ORANGE, linewidths=0)
ax.set_yscale("log"); ax.set_xlabel("n (vertices)"); ax.set_ylabel("build_tao_communications + 1")
ax.set_title("build_tao communications: three bands")
fig.tight_layout(); fig.savefig(OUT / "fig_build_tao_communications.png"); plt.close(fig)

# ----------------------------------------------------------------------------
# 6. Figures for the thesis (thesis notation, no titles: the captions give them)
# ----------------------------------------------------------------------------
THESIS_LOGLOG = False  # True adds the log-log panel next to the linear one
THESIS_REGIME_LABELS = {
    SHORT: r"short $S_{\mathrm{gen}}$",
    LONG: r"long $S_{\mathrm{gen}}$",
    EMPTY: r"empty $S_{\mathrm{gen}}$",
}
THESIS_YLABELS = {"execution_time": "Execution time (s)",
                  "total_comm": r"Communications $\mathrm{COMM}(S)$"}
THESIS_XLABEL = r"Number of agents $|V|$"


def thesis_scatter(ax, col, log=False):
    for reg in (EMPTY, SHORT, LONG):
        g = df[df.regime == reg]
        jitter = RNG.uniform(-3, 3, len(g))
        ax.scatter(g.n + jitter, g[col], s=6, alpha=0.25, color=REGIME_COLORS[reg],
                   label=THESIS_REGIME_LABELS[reg], linewidths=0)
    med = df.groupby("n")[col].median(); mean = df.groupby("n")[col].mean()
    ax.plot(med.index, med.values, color=C_INK, label="median")
    ax.plot(mean.index, mean.values, color=C_INK, ls="--", lw=1.5, label="mean")
    ax.set_xlabel(THESIS_XLABEL); ax.set_ylabel(THESIS_YLABELS[col])
    if log:
        ax.set_xscale("log"); ax.set_yscale("log")
    leg = ax.legend(markerscale=3, frameon=False, fontsize=8)
    for lh in leg.legend_handles:
        lh.set_alpha(1)


if ARGS.thesis_figures is not None:  # only on request, so another report cannot overwrite them
    thesis_dir = ARGS.thesis_figures
    if not thesis_dir.is_dir():
        raise SystemExit(f"--thesis-figures: {thesis_dir} does not exist")
    print(f"Thesis figures ({CSV.name}) -> {thesis_dir}")
    for col in THESIS_YLABELS:
        if THESIS_LOGLOG:
            fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
            thesis_scatter(axes[0], col); thesis_scatter(axes[1], col, log=True)
        else:
            fig, ax = plt.subplots(figsize=(7, 4))
            thesis_scatter(ax, col)
        fig.tight_layout(); fig.savefig(thesis_dir / f"fig_dispersion_{col}.png", dpi=200)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.scatter(df.n, df.build_tao_communications + 1, s=6, alpha=0.25, color=C_ORANGE, linewidths=0)
    ax.set_yscale("log"); ax.set_xlabel(THESIS_XLABEL)
    ax.set_ylabel(r"$\mathrm{COMM}(S_{\mathrm{gen}})+1$")
    fig.tight_layout(); fig.savefig(thesis_dir / "fig_build_tao_communications.png", dpi=200)
    plt.close(fig)

P("## Figures\n")
for f in sorted(OUT.glob("fig_*.png")):
    P(f"![{f.stem}]({f.name})")

(OUT / "report.md").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
print(f"\nResults in {OUT}")
