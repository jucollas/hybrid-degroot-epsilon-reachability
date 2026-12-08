"""
Summarizes `generation_stats.csv` (written by instrument_generation.py) by regime of the
generation phase.

Usage (from any folder):
    python3 data_analytics/generation_phase/summarize_regimes.py GENERATION_STATS_CSV

Prints the tables and writes them to `regime_summary.md` next to the input CSV, so that the
summary of each run stays with its data. The regimes use the same thresholds as
complexity_analysis.py: gen_comm = 0 (empty), <= 1e5 (short) or > 1e5 (long).
"""
import sys
from pathlib import Path

import pandas as pd

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
CSV = Path(sys.argv[1])


def md(frame: pd.DataFrame, fmt="{:.4g}") -> str:
    """Markdown table without depending on `tabulate`."""
    cell = lambda x: fmt.format(x) if isinstance(x, float) else str(x)
    head = "| " + " | ".join([str(frame.index.name or "")] + [str(c) for c in frame.columns]) + " |"
    sep = "|" + "---|" * (len(frame.columns) + 1)
    body = ["| " + " | ".join([str(i)] + [cell(x) for x in row]) + " |"
            for i, row in zip(frame.index, frame.itertuples(index=False))]
    return "\n".join([head, sep] + body)


d = pd.read_csv(CSV)
d["gen_comm"] = d["gen_comm"].fillna(0)
d["regime"] = pd.cut(d.gen_comm, [-1, 0, 1e5, float("inf")],
                     labels=["empty S_gen", "short S_gen", "long S_gen"])
d["delta0"] = (d.xu - d.xv).abs()
d["dist_tao"] = pd.concat([(d.xu - d.tao).abs(), (d.xv - d.tao).abs()], axis=1).min(axis=1)
d["dist_tao_rel"] = d.dist_tao / d.delta0
d["comm_per_cloning"] = d.path_comm / d.path_calls

cols = ["delta0", "dist_tao", "dist_tao_rel", "iters", "op_iii", "op_i", "op_ii",
        "path_calls", "comm_per_cloning", "path_comm", "direct_comm", "gen_comm"]
lines = [
    f"# Summary by regime ({len(d)} graphs, {CSV.name})\n",
    "## Runs by regime\n",
    md(d.regime.value_counts().sort_index().to_frame("runs")), "",
    "## Non-empty S_set by regime\n",
    md(pd.crosstab(d.regime, d.set_nonempty)), "",
    "## Length of P_u by regime\n",
    md(pd.crosstab(d.regime, d.path_len)), "",
    "## Medians by regime\n",
    md(d.groupby("regime", observed=False)[cols].median().T), "",
]
text = "\n".join(lines)
(CSV.parent / "regime_summary.md").write_text(text, encoding="utf-8")
print(text)
