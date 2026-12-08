import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "code", "random_walk"))

from Job_ins import analyze_job_ins_stay_length  # noqa: E402
from Job_swp import analyze_job_swp_stay_length  # noqa: E402
from Job_rev import analyze_job_rev_stay_length  # noqa: E402
from Ope_ins import analyze_ope_ins_stay_length  # noqa: E402
from Ope_swp import analyze_ope_swp_stay_length  # noqa: E402
from Ope_rev import analyze_ope_rev_stay_length  # noqa: E402

METHODS = [("Job-Ins", analyze_job_ins_stay_length), ("Job-Swap", analyze_job_swp_stay_length),
           ("Job-Rev", analyze_job_rev_stay_length), ("Ope-Ins", analyze_ope_ins_stay_length),
           ("Ope-Swap", analyze_ope_swp_stay_length), ("Ope-Rev", analyze_ope_rev_stay_length)]

# small instances (fast), covering several classical families and all five generators
DEFAULT_SAMPLE = ["ft/ft06", "la/la01", "abz/abz5", "orb/orb01",
                  "gen/gen0141", "gen/gen0986", "gen/gen1831", "gen/gen2676", "gen/gen3521"]  # 10x10, one per generator


def main():
    keys = sys.argv[1:] or DEFAULT_SAMPLE
    arch = pd.concat([
        pd.read_csv(os.path.join(REPO, "results/mean_stay_time/classical/classical_results_raw.csv"), encoding="utf-8-sig"),
        pd.read_csv(os.path.join(REPO, "results/mean_stay_time/generated/generated_results_raw.csv"), encoding="utf-8-sig"),
    ]).set_index("Instance")
    n_bad = 0
    for key in keys:
        root = "generated" if key.startswith("gen/") else "classical"
        path = os.path.join(REPO, "benchmarks", root, key + ".txt")
        for col, fn in METHODS:
            res = fn(path)
            got = round(res["mean_stay_length"], 4)
            exp = float(arch.loc[key, col])
            ok = abs(got - exp) < 1e-9
            n_bad += (not ok)
            print(f"{'OK  ' if ok else 'FAIL'} {key:14s} {col:9s} recomputed={got:.4f} archived={exp:.4f}")
    print("ALL VALUES REPRODUCED EXACTLY" if n_bad == 0 else f"{n_bad} VALUE(S) DIFFER")
    sys.exit(1 if n_bad else 0)


if __name__ == "__main__":
    main()
