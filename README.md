# Analysis of Search Spaces for the Job-Shop Scheduling Problem

This repository provides the detailed computational results and Python code associated with the following manuscript:

> P. Yang, J. Bernard, H. Manier, M.-A. Manier. *Analysis of search spaces for the job-shop scheduling problem.* European Journal of Operational Research (manuscript).

The computational experiments consider two encodings (`job`, `ope`) and three neighbourhood operators (`ins`, `swp`, `rev`).

## Benchmark Instances

The benchmark files are included unchanged in `benchmarks/` and are obtained from [SchedulingLab/jsp-instances](https://github.com/SchedulingLab/jsp-instances). The upstream licence is provided in `benchmarks/LICENSE_jsp-instances`.

- **Classical instances:** 242 instances (abz, dmu, ft, la, orb, swv, ta, yn) in `benchmarks/classical/`; see Van Hoorn (2018) for this collection.
- **Generated instances:** 2500 instances proposed by Strassl and Musliu (2022), with 10, 20, …, 100 jobs and machines, five generators and five instances per size and generator. The run script selects these from the 4225 generated instances included in `benchmarks/generated/gen/` (sizes with 1, 5 or 15 jobs or machines are skipped).
- **Small instances:** 2×3, 3×2 and 3×3 instances are included in `benchmarks/small_instances/aspl/`. Only the numbers of jobs and machines are used for the ASPL experiments.

## Repository Structure and Results

| Path | Content |
|---|---|
| `benchmarks/` | Benchmark and small instances |
| `results/diameter/` | Diameter results and summary CSV (Table 3) |
| `results/average_shortest_path/` | ASPL and pairwise distances (Table 4, Figure 3) |
| `results/mean_stay_time/` | Instance-level mean stay times (Figure 4) |
| `results/figure_data/` | Data and summary statistics for Tables 3–4 and Figures 3–4 |
| `figures/` | PDF files of Figures 2–4 |
| `code/` | Experiment, data processing, plotting and verification scripts |

The main result files are:

- `results/diameter/diameter_summary.csv`: results by size, encoding and operator; original JSON files are in `raw_json/`.
- `results/average_shortest_path/aspl_results_raw.csv`: ASPL for each small instance and combination.
- `results/average_shortest_path/pairwise_distances_*.csv`: shortest-path distances for each pair of solutions.
- `results/mean_stay_time/classical/classical_results_raw.csv`: 242 instance-level results.
- `results/mean_stay_time/generated/generated_results_raw.csv`: 2500 instance-level results.

The mean stay time CSV files contain an instance identifier and one value per encoding–neighbourhood combination. The tidy versions additionally include instance sizes and family or generator information. Original result files are preserved; derived files contain only reformatted data or summary statistics.

**The format and the columns of every result file are described in [`results/README.md`](results/README.md).**

## Installation

Use Python 3.12. Dependencies are listed in `requirements.txt` (NetworkX, pandas, NumPy and Matplotlib).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The commands below assume that this environment is active; without it, use `python3` instead of `python`.

## Reproducing the Experiments

Run the following commands from the repository root. Experiment outputs are written to `outputs/` without overwriting the archived results in `results/`.

### Diameter (Table 3)

```bash
mkdir -p outputs/diameter
for enc in job ope; do
  for op in ins swp rev; do
    for s in "2 3" "2 4" "2 5" "3 2" "3 3" "4 2"; do
      set -- $s
      python code/graph_analysis/diameter/diameter_parametrized.py --encoding "$enc" --operator "$op" --jobs "$1" --machines "$2" --out "outputs/diameter/${enc}${op}feasible_metrics_${1}j${2}m.json"
    done
  done
done
```


### Average Shortest Path Length (Table 4 and Figure 3)

```bash
python code/graph_analysis/average_shortest_path/run_all_aspl.py
```

Output: `outputs/average_shortest_path/results.csv` and `pairwise_distances_{2j3m,3j2m,3j3m}.csv`, in the format of the files in `results/average_shortest_path/`.

### Mean Stay Time (Figure 4)

```bash
python code/random_walk/classical_runall.py
python code/random_walk/generated_runall.py
```

Output: `outputs/random_walk/classical results.csv` and `outputs/random_walk/generated results.csv`, in the format of the raw files in `results/mean_stay_time/`. `generated_runall.py` can be interrupted and restarted: instances that already have all six values are skipped.

For each instance and combination, the experiment uses 20 random walks of 1000 steps, with a single random number generator initialized with seed 0. For the `ope` encoding, moves are resampled until feasible, with a limit of 5000 attempts per step; if the limit is reached, the solution is unchanged. Mean stay times are pooled over the 20 walks. The full runs can be computationally expensive.

To run a subset, for example one instance:

```bash
mkdir -p outputs/subset/ft && cp benchmarks/classical/ft/ft06.txt outputs/subset/ft/
JSP_CLASSICAL_DIR=outputs/subset python code/random_walk/classical_runall.py
```

The six scripts `Job_ins.py` … `Ope_rev.py` are called by the run-all scripts. Run directly, a script computes one combination for `abz5` and appends it to `outputs/random_walk/results.csv`, which must exist first:

```bash
mkdir -p outputs/random_walk
printf 'Instance,Job-Ins,Job-Swap,Job-Rev,Ope-Ins,Ope-Swap,Ope-Rev\n' > outputs/random_walk/results.csv
python code/random_walk/Job_ins.py
```

## Reproducing Tables and Figures

Regenerate the derived tables and summary CSV files in `results/` (their content is unchanged):

```bash
python code/data_processing/build_derived_tables.py
```

Table 3 is `results/figure_data/table3_diameter.csv`. Table 4 is `results/figure_data/table4_average_shortest_path.csv` (truncated to two decimals in the manuscript).

Regenerate Figures 2–4 from the archived data:

```bash
mkdir -p outputs/figures && cd outputs/figures
export MPLBACKEND=Agg
python ../../code/plotting/figure2_gantt.py
python ../../code/plotting/figure3_shortest_distance_boxplot.py ../../results/average_shortest_path/pairwise_distances_2j3m.csv distances_boxplot1.pdf
python ../../code/plotting/figure3_shortest_distance_boxplot.py ../../results/average_shortest_path/pairwise_distances_3j2m.csv distances_boxplot2.pdf
python ../../code/plotting/figure3_shortest_distance_boxplot.py ../../results/average_shortest_path/pairwise_distances_3j3m.csv distances_boxplot3.pdf
python ../../code/plotting/figure4_mean_stay_boxplot.py ../../results/mean_stay_time/classical/classical_results_raw.csv classical.pdf
python ../../code/plotting/figure4_mean_stay_boxplot.py ../../results/mean_stay_time/generated/generated_results_raw.csv generated.pdf
cd ../..
```

Output: the PDF files in `outputs/figures/`, corresponding to the files in `figures/`.


## References

- J. J. van Hoorn (2018). The current state of bounds on benchmark instances of the job-shop scheduling problem. *Journal of Scheduling*, 21(1), 127–128.
- J. Strassl, N. Musliu (2022). Instance space analysis and algorithm selection for the job shop scheduling problem. *Computers & Operations Research*, 141, 105661.
