# Hybrid DeGroot ε-Reachability

Constructive ε-consensus for the **Hybrid DeGroot** opinion model on strongly connected
influence graphs.

Given a network of agents with opinions in $[0, 1]$, a target opinion $\tau$ and a precision
$\varepsilon$, the engine builds a finite **communication schedule** that brings every agent
to within $\varepsilon$ of $\tau$. The schedule says which edges to activate at each time
step. If no such schedule exists, the engine reports that $\tau$ is not reachable.

The repository also contains a reproducible experiment pipeline that generates graphs (C++),
runs the engine on them (Python) and analyses how cost grows with graph size (Python/SciPy).

---

## The model

A network is a weighted directed graph $G = (V, E, I)$:

- every agent $v \in V$ has an opinion $x_v \in [0, 1]$;
- an edge $u \to v$ with influence $I_{uv} \in (0, 1]$ means **$u$ influences $v$**;
- for every agent, the total incoming influence is at most one: $\sum_{u} I_{uv} \le 1$;
- self-loops are not allowed.

At each time step $t$ only a chosen subset of edges $E_t \subseteq E$ communicates (the
"hybrid" part). The opinions are updated as

$$
x_v(t+1) = \Big(1 - \sum_{(u,v) \in E_t} I_{uv}\Big)x_v(t) + \sum_{(u,v) \in E_t} I_{uv}x_u(t).
$$

A **communication schedule** is the sequence $E_0, E_1, \dots, E_{T-1}$. The network reaches
**ε-consensus at τ** when $|x_v(T) - \tau| < \varepsilon$ for every agent $v$.

## How the engine builds a schedule

`Engine._compute_steps_consensus_python` (in `src/engine.py`) follows a constructive proof of
ε-reachability for strongly connected graphs. It runs in three phases:

| Phase | What it does |
|---|---|
| `build_alpha` | Picks the edge with minimum influence, $\alpha = (u, v)$. If both endpoints sit on the same side of $\tau$, it copies the most extreme opinion on the other side along a path, so that $\tau$ lies between $x_u$ and $x_v$. |
| `build_tao` | Runs a two-agent game on $\alpha$ and a return path $v \to u$ (the *Two Agent Generation* lemma) until one endpoint is within $\varepsilon/2$ of $\tau$. |
| `copy_all` | Builds a BFS tree (arborescence) from that agent and clones its opinion level by level, with a radius split evenly across the levels, until every agent is within $\varepsilon$ of $\tau$. |

Special cases:

- **Puppet graphs** (every edge has influence 1): agents can only copy each other, never
  average. So $\tau$ is reachable only if some agent already lies within $\varepsilon$ of it.
  The engine then goes straight to `copy_all`.
- **$\tau$ near the edge of the opinion range** (outside
  $[\min x + \varepsilon/2,\ \max x - \varepsilon/2]$): the engine skips generation and
  clones an agent already within $\varepsilon$ of $\tau$.
- **Unreachable target**: the engine returns `None`.

When the schedule is complete, the engine checks that ε-consensus was reached and raises
`ValueError` if not. It works on a copy of the opinions, so the model's state is not modified.

## Repository layout

```text
.
├── src/
│   ├── engine.py            # schedule construction (the core algorithm)
│   ├── graph.py             # Graph G=(V,E,I) with validation of the model constraints
│   ├── dataloader.py        # reads the graph file format
│   ├── model.py             # HybridModel: graph + target τ + engine
│   ├── view.py, controller.py   # PySimpleGUI interface (out of date, see Status)
│   ├── lib.rs               # Rust/PyO3 extension `opinion_core` (one update step)
│   ├── rust/lib.rs          # unfinished Rust port of the engine
│   └── test/test_engine.py  # regression tests for the engine
├── runs/
│   ├── run_test_save_all.py # experiment runner used by run_experiment.sh
│   ├── run_test.py          # older runner (flat folder, replications)
│   └── run_test_debug.py    # debugging variant
├── tools/graph_generation/  # C++ random graph generators
├── data_analytics/          # raw results and complexity analysis of the experiment
├── run_experiment.sh        # generate graphs + run the experiment
├── main.py                  # GUI entry point
├── Cargo.toml, pyproject.toml, requirements.txt
```

## Requirements

| To... | You need |
|---|---|
| Use the engine and run experiments | Python ≥ 3.10 (standard library only) |
| Generate graphs | `g++` with C++17 support (`std::filesystem`) |
| Run the analysis | `numpy`, `pandas`, `scipy`, `matplotlib` |
| Run the GUI | `PySimpleGUI`, `matplotlib`, `networkx` (see `requirements.txt`) |
| Build the Rust extension (optional) | Rust toolchain and `maturin` |

## Quick start

Run all commands from the repository root.

Write a graph file (`example.txt`):

```text
3 3
0 0.10
1 0.50
2 0.90
0 1 0.30
1 2 0.30
2 0 0.30
```

Compute a schedule:

```python
from src.model import HybridModel

model = HybridModel.from_file("example.txt")
model.set_tao(0.3)                     # or model.set_middle_tao()
schedule = model.find_consensus_steps(eps=1e-4)

if schedule is None:
    print("tau is not reachable")
else:
    for phase, steps in schedule.items():
        print(f"{phase:12s} steps={len(steps):4d} communications={sum(len(t) for t in steps)}")
```

```text
build_alpha  steps=   0 communications=0
build_tao    steps= 177 communications=177
copy_all     steps=  10 communications=10
```

`find_consensus_steps` returns either `None` or a dict with the keys `build_alpha`,
`build_tao` and `copy_all`. Each value is a list of time steps. Each time step is a list of
the edges active at that step, written as `(u, v, I_uv)` with **internal node indices**
(`0..n-1`, in file order). Use `Graph.indices_to_edge_pair` to map them back to node ids.

`HybridModel.demo()` returns a built-in five-agent network if you want to try the engine
without a file.

## Graph file format

```text
n_nodes n_edges
id_1 opinion_1
...
id_n opinion_n
u v influence
...
```

- Node ids are integers. Opinions must be in $[0, 1]$.
- Each edge line `u v w` means $u \to v$ with influence $w > 0$.
- Duplicate edges and self-edges are rejected, and the incoming influence of each node must
  not exceed 1.
- Tokens are separated by any whitespace.
- The engine assumes the graph is **strongly connected**. This is not checked when the file
  is loaded.

## Running the experiment pipeline

```bash
./run_experiment.sh
```

The script runs two steps.

**1. Graph generation** (`tools/graph_generation/run_generate_set_test.sh`) compiles
`generate_set_mega_test.cpp` and runs `./gen_set.out 10 1000 10 100`. The arguments are
`N_min N_max step repetitions`, so it produces 100 graphs for each
$n = 10, 20, \dots, 1000$ (10 000 graphs). Each graph is:

- a directed scale-free, strongly connected graph (expected in/out-degree 2, grown from a
  3-cycle);
- weighted with the same influence, 0.001, on every edge;
- given opinions by community: a directed Louvain partition hands each community its own
  sub-interval of $[0, 1]$.

The seed is fixed (123), so the set is reproducible. Graphs are written to
`data/generated-graphs/set_mega_test_01/s_<n>/t_<n>_<k>.txt`.

**2. Experiment** (`python -m runs.run_test_save_all --folder_test set_mega_test_01`) loads
every graph and sets $\tau$ to the midpoint of the minimum and maximum opinion. It then runs
the engine with $\varepsilon = 10^{-4}$ and writes:

| Output | Content |
|---|---|
| `artifacts/reports/report_<set>_<timestamp>.csv` | One row per graph (see below) |
| `artifacts/errors/error_report_<set>_<timestamp>.csv` | Error log (the error handling is currently commented out) |
| `artifacts/logs/staus_execute_<set>_<timestamp>.log` | Progress log |

Report columns: `n_verte_graph`, `n_edges_graph`, `n_file`, `tao`, `execution_time`, and for
each phase (`build_alpha`, `build_tao`, `copy_all`) the number of time steps (`*_steps`) and
of edge activations (`*_communications`).

For scale: in the reported run, the engine time alone added up to about three hours (10 000
runs, about 1.1 s each on average).

`data/` and `artifacts/` are git-ignored.

## Analysis

The raw results of the run presented in the thesis (`set_mega_test_01`) and their analysis
are in `data_analytics/` (see [its README](data_analytics/README.md) for every file and
command):

```bash
python3 data_analytics/complexity_analysis.py "data_analytics/report_set_mega_test_01_2026-12-07_00:37:32.csv"
```

The script writes tables, figures and a Markdown report to
`data_analytics/results_set_mega_test_01/`. `data_analytics/thesis_numbers.py` computes every
number that the thesis cites, and `data_analytics/generation_phase/` re-runs the set-up and
generation phases with counters to explain the regimes below. The analysis decisions and
conclusions are documented in `data_analytics/DECISIONS_AND_CONCLUSIONS.md`. The code and
data used in the thesis are tagged `thesis-set-mega-test-01`.

![Total communications vs n](data_analytics/results_set_mega_test_01/fig_dispersion_total_comm.png)

Main findings on the committed run (10 000 graphs, $n = 10 \dots 1000$):

- **Communications grow almost linearly with $n$.** The log-log exponent is 1.009 (95% CI
  [1.006, 1.011]). The best model by AIC is $a + b\,n$, with $a + b\,n^{1.003}$ almost as
  good; $n \log n$ and $n^2$ models are rejected by AIC.
- **Execution time grows almost linearly.** The exponent is 0.937 (95% CI [0.930, 0.940]),
  pulled below 1 by a fixed cost of about 0.02 s. The best fit is $a + b\,n^{0.98}$.
- **`copy_all` dominates.** It accounts for 99.3% (median) of all communications. Time is
  proportional to communications ($R^2 = 0.995$).
- **There are three execution regimes.** Normal runs make up 52%. A long `build_tao` phase
  appears in 37% of runs and costs about 150× the usual `build_tao` phase; this extra cost
  depends only very weakly on $n$ (Spearman $\rho = 0.04$). Runs with no `build_tao` phase
  make up 11%.
- **Caveat: $n$ and $m$ cannot be separated.** In this graph set $m = 4n - 9$ exactly, so
  every "O(n)" result is equally "O(m)". Telling them apart needs experiments that vary
  density at fixed $n$.

## Tests

```bash
python -m unittest -v src/test/test_engine.py
```

Each call to the engine runs in a separate process with a timeout, so an infinite loop is
reported as a failure instead of hanging the suite. The tests check the following against
the reachability theorems:

- termination;
- the reachable/unreachable verdict;
- strict ε-consensus;
- that replaying the schedule reproduces the result;
- the cloning bound.

Two environment variables tune the run:

- `ENGINE_RANDOM_N` sets the number of random instances per test (default 200);
- `ENGINE_TIMEOUT_SCALE` scales every timeout.

**Current status: 18 of 26 tests pass.** Six failures happen because the tests expect the
schedule as a flat list of time steps, while the engine now returns a dict of phases. The
other two are open limitations:

- the fixed cap of $10^5$ iterations, which is too low when the minimum influence is about
  $10^{-5}$;
- non-termination when the cloning radius falls below floating-point resolution.

## Rust extension (optional)

`src/lib.rs` builds a PyO3 module, `opinion_core`, with `next_opinions(opinions, edges,
enabled_edges)`. The function computes a single validated update step.

```bash
pip install maturin
maturin develop --release
```

The engine does **not** use this module at the moment; the schedule is computed in pure
Python. `src/rust/lib.rs` is an early, unfinished port of the engine and is not part of the
Cargo build.

## Status and known limitations

- **The GUI is out of date.** `main.py`, `src/view.py` and `src/controller.py` were written
  for an earlier version of `HybridModel`. The controller calls methods that no longer exist
  (`set_enabled_edges`, `next_time`, `find_consensus`, …). The view reads snapshot keys the
  model no longer provides (`time`, `backend`, `enabled_edges`). As a result,
  `python main.py` fails at startup.
- **Only one C++ program builds.** In `tools/graph_generation/`, only
  `generate_set_mega_test.cpp` compiles. `generate_set_of_test.cpp`,
  `generate-graph-simple.cpp`, `test.cpp` and the `Makefile` targets still call the
  generators as free functions, from before they were moved into the `Generator` class.
- **Strong connectivity is assumed, not checked.**
