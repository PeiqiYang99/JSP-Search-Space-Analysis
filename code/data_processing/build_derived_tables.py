import glob
import json
import os
import re

import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
R = lambda *p: os.path.join(REPO, *p)  # noqa: E731
METHODS = ["Job-Ins", "Job-Swap", "Job-Rev", "Ope-Ins", "Ope-Swap", "Ope-Rev"]
LABEL = {"Job-Ins": "job-ins", "Job-Swap": "job-swp", "Job-Rev": "job-rev",
         "Ope-Ins": "ope-ins", "Ope-Swap": "ope-swp", "Ope-Rev": "ope-rev"}


def instance_table(root):
    """instance_key, family, n_jobs, n_machines for every *.txt below benchmarks/<root>."""
    rows = []
    for path in sorted(glob.glob(R("benchmarks", root, "**", "*.txt"), recursive=True)):
        key = os.path.relpath(path, R("benchmarks", root))[:-4].replace(os.sep, "/")
        with open(path) as f:
            n, m = map(int, f.readline().split()[:2])
        rows.append({"instance_key": key, "family": key.split("/")[0], "n_jobs": n, "n_machines": m})
    return pd.DataFrame(rows)


def mean_stay():
    cl = pd.read_csv(R("results/mean_stay_time/classical/classical_results_raw.csv"), encoding="utf-8-sig")
    ge = pd.read_csv(R("results/mean_stay_time/generated/generated_results_raw.csv"), encoding="utf-8-sig")
    mc = instance_table("classical")
    mg = instance_table("generated")
    with open(R("benchmarks", "generated", "generated.json")) as f:
        gen = {"gen/" + d["name"]: d["generator"] for d in json.load(f)}
    mg["generator"] = mg["instance_key"].map(gen)

    cl_t = mc[["instance_key", "family", "n_jobs", "n_machines"]].merge(
        cl, left_on="instance_key", right_on="Instance", how="right", validate="one_to_one").drop(columns="Instance")
    ge_t = mg[["instance_key", "generator", "n_jobs", "n_machines"]].merge(
        ge, left_on="instance_key", right_on="Instance", how="right", validate="one_to_one").drop(columns="Instance")
    assert cl_t["family"].notna().all() and ge_t["generator"].notna().all()
    ren = {m: f"mean_stay_{LABEL[m].replace('-', '_')}" for m in METHODS}
    cl_t.rename(columns=ren).to_csv(R("results/mean_stay_time/classical/mean_stay_classical_242_tidy.csv"), index=False)
    ge_t.rename(columns=ren).to_csv(R("results/mean_stay_time/generated/mean_stay_generated_2500_tidy.csv"), index=False)

    rows = []
    for name, df in [("classical", cl), ("generated", ge)]:
        for m in METHODS:
            s = df[m]
            rows.append({"instance_set": name, "method": LABEL[m], "n_instances": int(s.count()),
                         "mean": s.mean(), "std": s.std(), "min": s.min(), "q1": s.quantile(.25),
                         "median": s.median(), "q3": s.quantile(.75), "max": s.max()})
    pd.DataFrame(rows).round(6).to_csv(R("results/figure_data/figure4_mean_stay_summary.csv"), index=False)



PAT = re.compile(r"^(job|ope)(ins|swp|rev)feasible_metrics_(\d)j(\d)m\.json$")


TABLE3_SIZES = [(2, 3), (2, 4), (2, 5), (3, 2), (3, 3), (4, 2), (5, 2)]
TABLE3_5X2 = {"job-ins": 8, "job-swp": 8, "job-rev": 8, "ope-ins": 8}


def diameter():
    rows = []
    for p in sorted(glob.glob(R("results/diameter/raw_json/*.json"))):
        f = os.path.basename(p)
        m = PAT.match(f)
        with open(p, encoding="utf-8") as fh:
            g = json.load(fh)["FeasibleGraph"]
        n, mm = int(m.group(3)), int(m.group(4))
        rows.append({"n_jobs": n, "n_machines": mm, "encoding": m.group(1), "operator": m.group(2),
                     "num_feasible_nodes": g["NumNodes"], "num_edges": g["NumEdges"],
                     "is_connected": g["IsConnected"], "diameter": g["Diameter"],
                     "in_table3_of_manuscript": (n, mm) in TABLE3_SIZES,
                     "source_file": f"raw_json/{f}"})
    df = pd.DataFrame(rows).sort_values(["n_jobs", "n_machines", "encoding", "operator"])
    df.to_csv(R("results/diameter/diameter_summary.csv"), index=False)
    t = df[df.in_table3_of_manuscript].copy()
    t["combo"] = t["encoding"] + "-" + t["operator"]
    tab = t.pivot_table(index=["n_jobs", "n_machines", "num_feasible_nodes"], columns="combo",
                        values="diameter", aggfunc="first").reset_index()
    cols = ["n_jobs", "n_machines", "num_feasible_nodes", "job-ins", "job-swp", "job-rev", "ope-ins", "ope-swp", "ope-rev"]
    tab = tab[cols].astype({c: "Int64" for c in cols[3:]})
    row = (tab.n_jobs == 5) & (tab.n_machines == 2)
    for c, v in TABLE3_5X2.items():
        tab.loc[row, c] = v
    tab.to_csv(R("results/figure_data/table3_diameter.csv"), index=False)


def aspl():
    a = pd.read_csv(R("results/average_shortest_path/aspl_results_raw.csv"), encoding="utf-8-sig")
    a.to_csv(R("results/figure_data/table4_average_shortest_path.csv"), index=False)
    rows = []
    for size in ["2j3m", "3j2m", "3j3m"]:
        d = pd.read_csv(R(f"results/average_shortest_path/pairwise_distances_{size}.csv"), encoding="utf-8-sig")
        for c in ["job-ins", "job-swp", "job-rev", "ope-ins", "ope-swp", "ope-rev"]:
            s = d[c]
            rows.append({"size": size, "method": c, "n_pairs": int(s.count()), "mean (=ASPL)": s.mean(),
                         "min": s.min(), "q1": s.quantile(.25), "median": s.median(), "q3": s.quantile(.75),
                         "max (=diameter)": s.max()})
    pd.DataFrame(rows).round(6).to_csv(R("results/figure_data/figure3_pairwise_distance_summary.csv"), index=False)


if __name__ == "__main__":
    os.makedirs(R("results/figure_data"), exist_ok=True)
    mean_stay()
    diameter()
    aspl()
    print("derived tables written")
