"""
Análisis estadístico: n_vertex_graph vs execution_time y vs comunicaciones totales.

Uso:
    python analisis_complejidad.py [ruta_csv]

Genera en ./resultados/:
    - resumen_por_n.csv        tendencia central y dispersión por cada n
    - anomalos.csv             ejecuciones marcadas como anómalas (y por qué)
    - ajustes_modelos.csv      comparación de modelos de complejidad (AIC, R^2)
    - fig_*.png                gráficas
    - reporte.md               resumen en texto

Las decisiones de análisis (qué columnas se usan y por qué) y las conclusiones están
documentadas en DECISIONES_Y_CONCLUSIONES.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats, optimize

HERE = Path(__file__).parent
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else next(HERE.glob("report_*.csv"))
OUT = HERE / "resultados"
OUT.mkdir(exist_ok=True)

RNG = np.random.default_rng(0)
N_BOOT = 2000
C_BLUE, C_ORANGE, C_AQUA, C_INK, C_MUTED = "#2a78d6", "#eb6834", "#1baf7a", "#0b0b0b", "#8a8984"
SLOW, NO_TAO = "long build_tao phase", "no build_tao phase"
REGIME_COLORS = {"normal": C_BLUE, SLOW: C_ORANGE, NO_TAO: C_AQUA}

plt.rcParams.update({
    "figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.8,
    "axes.edgecolor": C_MUTED, "axes.labelcolor": C_INK, "font.size": 10,
    "lines.linewidth": 2,
})


def md_table(frame: pd.DataFrame, index=True) -> str:
    """Tabla markdown sin depender de 'tabulate'."""
    f = frame.reset_index() if index else frame
    fmt = lambda v: f"{v:.4g}" if isinstance(v, (float, np.floating)) else str(v)
    lines = ["| " + " | ".join(map(str, f.columns)) + " |",
             "|" + "---|" * len(f.columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in f.itertuples(index=False)]
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# 1. Carga y variables derivadas
# ----------------------------------------------------------------------------
df = pd.read_csv(CSV).rename(columns={"n_verte_graph": "n"})
df["total_comm"] = (df.build_alpha_communications + df.build_tao_communications
                    + df.copy_all_communications)
# Los *_steps (instantes de tiempo por fase) se comportan de forma errática y no
# forman parte del análisis: solo se usan las comunicaciones por fase.
df = df.drop(columns=[c for c in df.columns if c.endswith("_steps")])
# Regímenes según las comunicaciones de la fase build_tao.
df["regimen"] = np.select(
    [df.build_tao_communications == 0, df.build_tao_communications > 1e5],
    [NO_TAO, SLOW], default="normal")

METRICS = {"execution_time": "Tiempo de ejecución (s)",
           "total_comm": "Comunicaciones totales"}
PLOT_LABELS = {"execution_time": "Execution time (s)",
               "total_comm": "Total communications"}
# Nota: la columna `tao` (valor objetivo del consenso, punto medio entre la opinión
# mínima y máxima) NO se usa en este análisis: no es la variable evaluada aquí.
# Los regímenes se definen por `build_tao_communications` (comunicaciones de una
# fase del algoritmo), no por el valor de tao.
df = df.drop(columns=["tao"])
report = []
P = report.append

P(f"# Análisis de complejidad experimental\n\nArchivo: `{CSV.name}` — {len(df)} ejecuciones, "
  f"{df.n.nunique()} tamaños de grafo (n = {df.n.min()}…{df.n.max()}), "
  f"{df.groupby('n').size().min()} repeticiones por tamaño.\n")

slope_m, icpt_m, r_m, *_ = stats.linregress(df.n, df.n_edges_graph)
P("## 0. Advertencia de diseño experimental\n")
P(f"El número de aristas es una función exacta de n: m = {slope_m:.2f}·n {icpt_m:+.2f} "
  f"(R² = {r_m**2:.6f}). Por tanto **n y m son perfectamente colineales**: con estos datos "
  "no es posible separar el efecto de n del de m. Cualquier conclusión del tipo "
  "\"O(n)\" es igualmente \"O(m)\" o \"O(n+m)\". Para estimar la dependencia en m por separado "
  "se necesitan experimentos que varíen la densidad con n fijo.\n")

# ----------------------------------------------------------------------------
# 2. Tendencia central y dispersión por n
# ----------------------------------------------------------------------------
def summary(s: pd.Series) -> pd.Series:
    q1, q3 = s.quantile([0.25, 0.75])
    return pd.Series({
        "media": s.mean(), "mediana": s.median(),
        "media_recortada_10": stats.trim_mean(s, 0.10),
        "desv_est": s.std(), "IQR": q3 - q1, "MAD": stats.median_abs_deviation(s),
        "CV": s.std() / s.mean(), "min": s.min(), "max": s.max(),
        "asimetria": stats.skew(s),
    })

rows = []
for col in METRICS:
    t = df.groupby("n")[col].apply(summary).unstack()
    t.columns = [f"{col}__{c}" for c in t.columns]
    rows.append(t)
by_n = pd.concat(rows, axis=1)
by_n["prop_regimen_lento"] = df.groupby("n").regimen.apply(lambda s: (s == SLOW).mean())
by_n.to_csv(OUT / "resumen_por_n.csv")

P("## 1. Tendencia central y dispersión\n")
for col, label in METRICS.items():
    s = df[col]
    P(f"**{label}** (global): media = {s.mean():.4g}, mediana = {s.median():.4g}, "
      f"desv. est. = {s.std():.4g}, asimetría = {stats.skew(s):.2f}.\n")
    sel = by_n.loc[[10, 100, 500, 1000],
                   [f"{col}__media", f"{col}__mediana", f"{col}__media_recortada_10",
                    f"{col}__CV", f"{col}__asimetria"]]
    sel.columns = ["media", "mediana", "media recortada 10%", "CV", "asimetría"]
    P(md_table(sel) + "\n")
P("Dentro de cada n la media es mayor que la mediana (asimetría positiva): hay una cola "
  "de ejecuciones caras. Por eso la **mediana** (o la media recortada) es la medida de "
  "tendencia central recomendada para estimar la complejidad.\n")

for col, label in METRICS.items():
    h, p = stats.kruskal(*[g[col].values for _, g in df.groupby("n")])
    rho, prho = stats.spearmanr(df.n, df[col])
    P(f"- {label}: Kruskal–Wallis H = {h:.1f}, p = {p:.2g}; Spearman ρ(n, ·) = {rho:.3f} (p = {prho:.2g}).")
P("")

# ----------------------------------------------------------------------------
# 3. Regímenes (mezcla) y datos anómalos
# ----------------------------------------------------------------------------
P("## 2. Datos anómalos\n")
reg_tab = df.groupby("regimen").agg(
    ejecuciones=("n", "size"),
    alpha_comm_mediana=("build_alpha_communications", "median"),
    tao_comm_mediana=("build_tao_communications", "median"),
    copy_comm_mediana=("copy_all_communications", "median"),
    tiempo_mediana=("execution_time", "median"),
    comm_mediana=("total_comm", "median"))
reg_tab["porcentaje"] = 100 * reg_tab.ejecuciones / len(df)
P("### 2.1 Las ejecuciones forman tres regímenes, no son \"outliers\" aislados\n")
P(md_table(reg_tab) + "\n")
chi_p = stats.chi2_contingency(pd.crosstab(pd.cut(df.n, 5), df.regimen))[1]
slow = df[df.regimen == SLOW]
rho_slow, p_slow = stats.spearmanr(slow.n, slow.build_tao_communications)
P(f"- En el régimen lento `build_alpha_communications` vale 0 y `build_tao_communications` está entre 10⁵ y 4·10⁶ "
  f"(≈100× lo normal). Ocurre en ~{100*len(slow)/len(df):.0f}% de las ejecuciones y en todos los tamaños.")
P(f"- Su costo **no depende de n** (Spearman ρ(n, build_tao_communications) = {rho_slow:.3f}, p = {p_slow:.2g}): "
  "es un costo extra aproximadamente constante que se suma al costo que sí crece con n.")
P(f"- La proporción de cada régimen cambia poco con n (χ² p = {chi_p:.2g}).")
P("- Recomendación: no eliminar estas ejecuciones; son comportamiento real del algoritmo. "
  "Investigar qué lo dispara (p.ej. qué hace que la fase build_alpha no realice comunicaciones). Reportar la complejidad "
  "por régimen y en conjunto.\n")

def flag(g, col):
    q1, q3 = g[col].quantile([0.25, 0.75]); iqr = q3 - q1
    med = g[col].median(); mad = stats.median_abs_deviation(g[col], scale="normal")
    z = (np.abs(g[col] - med) / mad) > 3.5 if mad > 0 else pd.Series(False, index=g.index)
    return pd.DataFrame({
        f"{col}_IQR": (g[col] < q1 - 1.5 * iqr) | (g[col] > q3 + 1.5 * iqr),
        f"{col}_z_robusto": z,
    }, index=g.index)

flags = pd.concat([pd.concat([flag(g, c) for c in METRICS], axis=1)
                   for _, g in df.groupby("n")]).loc[df.index]
P("### 2.2 Detección clásica por cada n (regla IQR 1.5× y z robusto MAD > 3.5)\n")
P("| Criterio | Ejecuciones marcadas | % |\n|---|---:|---:|")
for c in flags.columns:
    P(f"| {c} | {flags[c].sum()} | {100*flags[c].mean():.1f} |")

df["resid_log_time"] = np.nan
for reg, g in df.groupby("regimen"):
    b = np.polyfit(np.log(g.n), np.log(g.execution_time), 1)
    df.loc[g.index, "resid_log_time"] = np.log(g.execution_time) - np.polyval(b, np.log(g.n))
mad_r = df.groupby("regimen").resid_log_time.transform(
    lambda r: stats.median_abs_deviation(r, scale="normal"))
df["outlier_en_regimen"] = (df.resid_log_time.abs() / mad_r) > 3.5
P(f"\nTras separar por régimen y quitar la tendencia en n, solo **{df.outlier_en_regimen.sum()}** "
  f"ejecuciones ({100*df.outlier_en_regimen.mean():.2f}%) tienen un tiempo anómalo "
  "(|z robusto| > 3.5 del residuo log-log). Esas sí son candidatas a ruido de medición.\n")
out = pd.concat([df, flags], axis=1)
out[out[list(flags.columns) + ["outlier_en_regimen"]].any(axis=1)].to_csv(OUT / "anomalos.csv", index=False)

# ----------------------------------------------------------------------------
# 4. Estimación de complejidad
# ----------------------------------------------------------------------------
P("## 3. Estimación experimental de la complejidad\n")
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
        res.append({"modelo": name, "params": ", ".join(f"{v:.4g}" for v in p),
                    "R2": 1 - rss / np.sum((y - y.mean()) ** 2),
                    "AIC": nobs * np.log(rss / nobs) + 2 * k})
    r = pd.DataFrame(res).sort_values("AIC")
    r["dAIC"] = r.AIC - r.AIC.min()
    return r

def boot_loglog_slope(d, col):
    """IC bootstrap de la pendiente log-log, remuestreando ejecuciones dentro de cada n."""
    groups = [g[col].values for _, g in d.groupby("n")]
    ns = np.log(np.array(sorted(d.n.unique()), dtype=float))
    slopes = np.empty(N_BOOT)
    for i in range(N_BOOT):
        meds = [np.median(RNG.choice(v, len(v))) for v in groups]
        slopes[i] = np.polyfit(ns, np.log(meds), 1)[0]
    return np.percentile(slopes, [2.5, 97.5])

all_fits = []
for col, label in METRICS.items():
    P(f"### {label}\n")
    P("| Subconjunto | pendiente log-log (mediana por n) | IC 95% bootstrap | R² |\n|---|---:|---:|---:|")
    for name, d in [("todas", df)] + [(r, g) for r, g in df.groupby("regimen")]:
        med = d.groupby("n")[col].median()
        r = stats.linregress(np.log(med.index.values.astype(float)), np.log(med.values))
        lo, hi = boot_loglog_slope(d, col)
        P(f"| {name} | {r.slope:.3f} | [{lo:.3f}, {hi:.3f}] | {r.rvalue**2:.4f} |")
    med = df.groupby("n")[col].median()
    fits = fit_models(med.index.values.astype(float), med.values)
    fits.insert(0, "metrica", col)
    all_fits.append(fits)
    P("\nModelos ajustados a la mediana por n (menor AIC = mejor; dAIC > 10 = evidencia fuerte en contra):\n")
    P(md_table(fits[["modelo", "params", "R2", "dAIC"]], index=False) + "\n")
pd.concat(all_fits).to_csv(OUT / "ajustes_modelos.csv", index=False)

X = np.c_[np.ones(len(df)), df.copy_all_communications, df.build_tao_communications, df.build_alpha_communications]
beta, *_ = np.linalg.lstsq(X, df.execution_time, rcond=None)
r2 = 1 - np.sum((df.execution_time - X @ beta) ** 2) / np.sum((df.execution_time - df.execution_time.mean()) ** 2)
share = (df.copy_all_communications / df.total_comm).median()
P("### Componentes del costo\n")
P(f"- `copy_all_communications` aporta en mediana el {100*share:.1f}% de las comunicaciones totales; "
  "es el término que crece con n.")
P(f"- Un modelo lineal tiempo ≈ c₀ + c₁·copy_all_comm + c₂·build_tao_comm + c₃·build_alpha_comm explica "
  f"R² = {r2:.3f} del tiempo: el tiempo es básicamente proporcional al número de comunicaciones "
  f"(c₀ = {beta[0]:.3g} s, c₁ = {beta[1]:.3g} s/comunicación, c₂ = {beta[2]:.3g} s/comunicación tao).\n")

# ----------------------------------------------------------------------------
# 5. Figuras
# ----------------------------------------------------------------------------
def scatter_with_median(ax, col, label, log=False):
    for reg, c in REGIME_COLORS.items():
        g = df[df.regimen == reg]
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

for col, label in PLOT_LABELS.items():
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
        ax.hist(norm[df.regimen == reg], bins=bins, color=c, alpha=0.6, label=reg)
    ax.set_xscale("log")
    ax.set_xlabel(f"{label} / median for its n (log scale)"); ax.set_ylabel("runs")
    ax.set_title("Distribution normalized by graph size")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / f"fig_hist_normalizado_{col}.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
ax.scatter(df.n, df.build_tao_communications + 1, s=6, alpha=0.25, color=C_ORANGE, linewidths=0)
ax.set_yscale("log"); ax.set_xlabel("n (vertices)"); ax.set_ylabel("build_tao_communications + 1")
ax.set_title("build_tao communications: three bands, independent of n")
fig.tight_layout(); fig.savefig(OUT / "fig_build_tao_communications.png"); plt.close(fig)

P("## Figuras\n")
for f in sorted(OUT.glob("fig_*.png")):
    P(f"![{f.stem}]({f.name})")

(OUT / "reporte.md").write_text("\n".join(report), encoding="utf-8")
print("\n".join(report))
print(f"\nResultados en {OUT}")
