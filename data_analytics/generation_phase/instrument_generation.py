"""
Instrumented re-execution of the set-up and generation phases on the experiment instances.

The thesis (chapter Experimental Results) explains the three regimes of the generation phase
(`build_tao`, S_gen) and the number of levels L of the BFS tree of the cloning phase
(`copy_all`, S_cln) with this script. It re-runs, on the same graphs as the experiment,
the set-up phase (`build_alpha`, S_set) and the generation phase with an engine that counts
what `Engine._build_node_tao` does in each iteration, and records:

- the edge alpha = (u, v) and the path P_u (v ~> u) used by the generation phase;
- how many times each operation is applied: S_(i) (`op_i`, only (u, v) is activated),
  S_(ii) (`op_ii`, P_u is cloned and then (w, u) is activated) and S_(iii) (`op_iii`,
  both edges are activated, after cloning P_u);
- how many times P_u is cloned (`path_calls`) and the communications of those clonings
  (`path_comm`) and of the edges (u, v) and (w, u) (`direct_comm`);
- the root r of the cloning phase and the number of levels L of its BFS tree, counting the
  root (`bfs_levels`).

The cloning phase S_cln is NOT simulated: only its BFS tree is computed (to get L) and an
empty sequence is returned, so the final consensus check is disabled too. S_cln does not
affect anything recorded here, and it is the most expensive phase.

Two checks guard the results:

- the instrumented copy of `_build_node_tao` is run side by side with the original
  `Engine._build_node_tao` on a copy of the opinions, and both must produce the same
  number of steps and the same final opinions (`AssertionError` otherwise);
- the construction is deterministic, so COMM(S_set), COMM(S_gen) and tau of this
  re-execution must equal those of the experiment report. With `--report`, the script
  compares every row and exits with an error if any of them differs.

Usage (from the repository root):
    python3 data_analytics/generation_phase/instrument_generation.py \\
        --graphs data/generated-graphs/set_mega_test_01 \\
        --report "data_analytics/report_set_mega_test_01_2026-12-07_00:37:32.csv" \\
        --output data_analytics/generation_phase/set_mega_test_01/generation_stats.csv \\
        [--processes 4] [--sizes 10 20 ...]

The graphs are not stored in the repository: they are regenerated with
`tools/graph_generation/run_generate_set_test.sh` (fixed seed, see the README).
"""
import argparse
import csv
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from src.engine import Engine  # noqa: E402
from src.model import HybridModel  # noqa: E402

EPS = 1e-4  # same precision as runs/run_test_save_all.py
RECORD = {}  # one row of the output; each worker process has its own copy


class InstrumentedEngine(Engine):
    """Engine that copies the logic of `_build_node_tao` and adds counters.

    To make sure that the copy does not deviate from the original, every call also runs
    `Engine._build_node_tao` on a copy of the opinions and requires both to produce the
    same number of steps and the same final opinions.
    """

    def _get_bfs_levels(self, s, G):
        levels = Engine._get_bfs_levels(s, G)
        RECORD["bfs_levels"] = len(levels)
        return levels

    def _build_alpha_edge(self, beta, opinions, adj_graph, tao):
        RECORD["set_nonempty"] = True
        return super()._build_alpha_edge(beta, opinions, adj_graph, tao)

    def _build_node_tao(self, alpha_edge, opinions, path, tao, eps, timeout=10**5):
        reference = list(opinions)
        reference_steps = Engine._build_node_tao(self, alpha_edge, reference, path, tao, eps, timeout)

        u, v, puv = alpha_edge
        w, _, pwu = path[-1]
        RECORD.update(path_len=len(path), xu=opinions[u], xv=opinions[v], tao=tao)
        count = dict(op_iii=0, op_i=0, op_ii=0, path_comm=0, path_calls=0, direct_comm=0)
        ans = []
        low, high = self._get_low_and_high(tao, eps)
        side_u = opinions[u] > tao
        side_v = opinions[v] > tao
        lambda_path = eps * (1 - puv) / (2 - eps)  # same as Engine._build_node_tao
        RECORD["lambda_path"] = lambda_path

        def clone_path():
            steps = self._copy_opinion_path(path[:-1], opinions, lambda_path)
            count["path_calls"] += 1
            count["path_comm"] += sum(len(e) for e in steps)
            ans.extend(steps)

        i = 0
        while not (low < opinions[u] < high or low < opinions[v] < high) and i < timeout:
            swap_v = ((opinions[v] + (puv * (opinions[u] - opinions[v]))) > tao) ^ side_v
            swap_u = ((opinions[u] + (pwu * (opinions[v] - opinions[u]))) > tao) ^ side_u
            if not (swap_u ^ swap_v):  # S_(iii)
                count["op_iii"] += 1
                if len(path) == 1:
                    temp = opinions[v]
                    opinions[v] += puv * (opinions[u] - opinions[v])
                    opinions[u] += pwu * (temp - opinions[u])
                    ans.append([(u, v, puv), (v, u, pwu)])
                else:
                    clone_path()
                    opinions[v] += puv * (opinions[u] - opinions[v])
                    ans.append([(u, v, puv)])
                    opinions[u] += pwu * (opinions[w] - opinions[u])
                    ans.append([(w, u, pwu)])
                count["direct_comm"] += 2
            elif not swap_v:  # S_(i)
                count["op_i"] += 1
                opinions[v] += puv * (opinions[u] - opinions[v])
                ans.append([(u, v, puv)])
                count["direct_comm"] += 1
            elif not swap_u:  # S_(ii)
                count["op_ii"] += 1
                if len(path) > 1:
                    clone_path()
                opinions[u] += pwu * (opinions[w] - opinions[u])
                ans.append([(w, u, pwu)])
                count["direct_comm"] += 1
            side_u = opinions[u] > tao
            side_v = opinions[v] > tao
            i += 1

        assert len(ans) == len(reference_steps), "the instrumented copy deviates from the original"
        assert all(abs(p - q) < 1e-12 for p, q in zip(reference, opinions)), \
            "the instrumented copy deviates from the original"
        count["iters"] = i
        count["gen_comm"] = sum(len(e) for e in ans)
        RECORD.update(count)
        return ans


class NoCloningEngine(InstrumentedEngine):
    """InstrumentedEngine that also records (u, v), P_u, r and L, and skips simulating S_cln."""

    def _build_node_tao(self, alpha_edge, opinions, path, tao, eps, timeout=10**5):
        RECORD["u"], RECORD["v"] = alpha_edge[0], alpha_edge[1]
        RECORD["path_nodes"] = "-".join(str(e[0]) for e in path) + f"-{path[-1][1]}"
        return super()._build_node_tao(alpha_edge, opinions, path, tao, eps, timeout)

    def _copy_opinion_all(self, source_node, opinions, adj_graph, eps):
        RECORD["root"] = source_node
        RECORD["lambda_cln"] = eps
        RECORD["dist_root_tao"] = abs(opinions[source_node] - RECORD["tao_run"])
        self._get_bfs_levels(source_node, adj_graph)  # records bfs_levels = L
        return []

    def _check_all(self, opinions, tao, eps):
        pass  # S_cln was not simulated, so the consensus check does not apply here


def run_instance(graph_file: Path) -> dict:
    RECORD.clear()
    RECORD["set_nonempty"] = False
    model = HybridModel.from_file(graph_file)
    model._engine = NoCloningEngine()
    model.set_middle_tao()  # same tau as runs/run_test_save_all.py
    RECORD["tao_run"] = model.get_tao()
    steps = model.find_consensus_steps(EPS)
    for phase in ("build_alpha", "build_tao"):
        RECORD[f"{phase}_comm"] = sum(len(e) for e in steps[phase])
    RECORD["n"] = len(model._graph.get_opinions())
    RECORD["n_file"] = int(graph_file.stem.split("_")[2])
    RECORD["file"] = graph_file.name
    return dict(RECORD)


def compare_with_report(rows: list[dict], report: Path) -> None:
    import pandas as pd

    ref_table = pd.read_csv(report).set_index(["n_verte_graph", "n_file"])
    mismatches = []
    for r in rows:
        ref = ref_table.loc[(r["n"], r["n_file"])]
        if (r["build_alpha_comm"] != ref.build_alpha_communications
                or r["build_tao_comm"] != ref.build_tao_communications
                or abs(r["tao_run"] - ref.tao) > 1e-12):
            mismatches.append(r["file"])
    print(f"Comparison with {report.name}: {len(rows) - len(mismatches)}/{len(rows)} "
          "rows with identical COMM(S_set), COMM(S_gen) and tau")
    if mismatches:
        raise SystemExit(f"Rows that do not match: {mismatches[:20]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--graphs", type=Path, required=True,
                    help="folder with s_<n>/t_<n>_<k>.txt graph files")
    ap.add_argument("--output", type=Path, required=True, help="output CSV")
    ap.add_argument("--report", type=Path, default=None,
                    help="experiment report to compare against, row by row")
    ap.add_argument("--processes", type=int, default=4)
    ap.add_argument("--sizes", type=int, nargs="*", default=None,
                    help="only these |V| (default: all)")
    args = ap.parse_args()

    # largest graphs first, so that the slowest instances do not start last
    files = sorted(args.graphs.glob("s_*/t_*.txt"),
                   key=lambda p: (-int(p.parent.name[2:]), int(p.stem.split("_")[2])))
    if args.sizes:
        files = [p for p in files if int(p.parent.name[2:]) in set(args.sizes)]
    if not files:
        raise SystemExit(f"No graph files found in {args.graphs}")
    rows = []
    with Pool(args.processes) as pool:
        for i, r in enumerate(pool.imap_unordered(run_instance, files, chunksize=1), 1):
            rows.append(r)
            if i % 250 == 0 or i == len(files):
                print(f"{i}/{len(files)}", flush=True)
    rows.sort(key=lambda r: (r["n"], r["n_file"]))

    if args.report is not None:
        compare_with_report(rows, args.report)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for r in rows for k in r})
    with open(args.output, "w", newline="") as fh:
        writer = csv.DictWriter(fh, keys)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows in {args.output}")


if __name__ == "__main__":
    main()
