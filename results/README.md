# Results

This file describes every result file: its content, format and the computational experiment that
produced it. How to run the experiments is described in the main [`README.md`](../README.md).

Notation: `job` = job list encoding, `ope` = operation list encoding; `ins` = insertion, `swp` =
swap, `rev` = reverse. Sizes are written n×m (n jobs, m machines) or `<n>j<m>m`.

Files ending in `_raw.csv` and the files in `results/diameter/raw_json/` and
`results/average_shortest_path/` are unchanged copies of the files written by the original
programs. `*_tidy.csv`, `diameter_summary.csv` and `results/figure_data/*` were derived from them
by `code/data_processing/build_derived_tables.py` (re-formatting and summary statistics only).

## 1. Mean equivalence-class stay time (Figure 4) — `results/mean_stay_time/`

| File | Rows | Content |
|---|---|---|
| `classical/classical_results_raw.csv` | 242 | one row per classical instance |
| `generated/generated_results_raw.csv` | 2500 | one row per generated instance |
| `classical/mean_stay_classical_242_tidy.csv` | 242 | same values + family and size |
| `generated/mean_stay_generated_2500_tidy.csv` | 2500 | same values + generator and size |

Columns of the raw files:

| Column | Meaning |
|---|---|
| `Instance` | instance key, e.g. `abz/abz5`, `gen/gen0141` |
| `Job-Ins`, `Job-Swap`, `Job-Rev`, `Ope-Ins`, `Ope-Swap`, `Ope-Rev` | mean stay time of the combination (4 decimals) |

The tidy files have the columns `instance_key`, `family` (classical) or `generator` (generated),
`n_jobs`, `n_machines`, and `mean_stay_job_ins`, `mean_stay_job_swp`, `mean_stay_job_rev`,
`mean_stay_ope_ins`, `mean_stay_ope_swp`, `mean_stay_ope_rev`.

The **mean stay time** is the average number of consecutive solutions visited by a random walk
that stay in the same equivalence class (two solutions are equivalent if they decode to the same
machine list). It is pooled over 20 walks of 1000 steps (settings in the main `README.md`). A
value of 1 means that every step leaves the class. There is no missing value. Only this pooled
value was saved by the original program; the results of the individual walks were not stored.

## 2. Diameter (Table 3) — `results/diameter/`

Each search space was enumerated completely: the nodes are all feasible solutions, and two
solutions are linked if one move of the operator transforms one into the other (undirected, no
self-loops). The diameter was computed with `networkx.diameter`.

`raw_json/` contains one file per (encoding, operator, size), written by the original diameter
scripts. File name: `<encoding><operator>feasible_metrics_<n>j<m>m.json`. Content:

```
{"FeasibleGraph": {"NumNodes": ..., "NumEdges": ..., "IsConnected": ..., "Diameter": ...,
                   "ComponentDiameters": [...], "MaxComponentDiameter": ...},
 "FeasibleNodeDegree": {"<solution>": <degree>, ...}}
```

`FeasibleNodeDegree` gives the degree of every solution (a job sequence such as `"112122"` or an
operation sequence, operations numbered 1…n·m job by job). It is part of the original output file.

| Sizes | Combinations |
|---|---|
| 2×3, 2×4, 2×5, 3×2, 3×3, 4×2 | all six |
| 5×2 (113,400 solutions) | ope-swp, ope-rev |

All seven sizes are reported in Table 3.

`diameter_summary.csv` has one row per JSON file:

| Column | Meaning |
|---|---|
| `n_jobs`, `n_machines` | instance size |
| `encoding`, `operator` | combination |
| `num_feasible_nodes`, `num_edges` | number of feasible solutions and of edges of the search-space graph |
| `is_connected`, `diameter` | connectivity and diameter |
| `in_table3_of_manuscript` | `True` for the sizes reported in Table 3 (all seven sizes, so all rows) |
| `source_file` | JSON file in `raw_json/` |

## 3. ASPL and pairwise distances (Table 4, Figure 3) — `results/average_shortest_path/`

The shortest-path distances were computed by breadth-first search from every solution of the
completely enumerated search space (same graphs as for the diameter).

`aspl_results_raw.csv`, one row per small instance:

| Column | Meaning |
|---|---|
| `Instance` | `2-job-3-machine`, `3-job-2-machine`, `3-job-3-machine` |
| `feasible num` | number of feasible solutions (20, 90, 1680) |
| `job-ins` … `ope-rev` | ASPL of the combination: mean shortest-path length over all pairs of solutions (6 decimals) |

The manuscript shows these values truncated to two decimals (e.g. 1.647368 → 1.64).

`pairwise_distances_2j3m.csv` (190 rows), `pairwise_distances_3j2m.csv` (4,005 rows) and
`pairwise_distances_3j3m.csv` (1,410,360 rows), one row per pair of solutions:

| Column | Meaning |
|---|---|
| `pair` | `a-b` with a < b; solutions are numbered in lexicographic order, the same numbering for job and ope |
| `job-ins` … `ope-rev` | shortest-path distance (number of moves) between the two solutions |

The mean of a column equals the ASPL of Table 4; its maximum equals the diameter of Table 3.

## 4. Table and figure data — `results/figure_data/`

| File | Content | Columns |
|---|---|---|
| `table3_diameter.csv` | Table 3 | `n_jobs`, `n_machines`, `num_feasible_nodes`, then the diameter of each combination `job-ins` … `ope-rev`; one row per size |
| `table4_average_shortest_path.csv` | Table 4 | same columns as `aspl_results_raw.csv` |
| `figure3_pairwise_distance_summary.csv` | statistics of the Figure 3 distributions | `size`, `method`, `n_pairs`, `mean (=ASPL)`, `min`, `q1`, `median`, `q3`, `max (=diameter)` |
| `figure4_mean_stay_summary.csv` | statistics of the Figure 4 distributions | `instance_set` (classical / generated), `method`, `n_instances`, `mean`, `std`, `min`, `q1`, `median`, `q3`, `max` |

## 5. Figures — `figures/`

| File | Figure | Data |
|---|---|---|
| `figure2_decoded_schedule/schedule.pdf` | Figure 2 | schedule written in `figure2_gantt.py` |
| `figure3_shortest_distances/distances_boxplot1.pdf`, `distances_boxplot2.pdf`, `distances_boxplot3.pdf` | Figure 3 (a) 2×3, (b) 3×2, (c) 3×3 | `pairwise_distances_2j3m.csv`, `_3j2m.csv`, `_3j3m.csv` |
| `figure4_mean_stay/classical.pdf`, `generated.pdf` | Figure 4 (a), (b) | `classical_results_raw.csv`, `generated_results_raw.csv` |
