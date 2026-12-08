import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import Job_ins, Job_swp, Job_rev, Ope_ins, Ope_swp, Ope_rev  # noqa: E402,E401

SIZE_TAG = {"2-job-3-machine": "2j3m", "3-job-2-machine": "3j2m", "3-job-3-machine": "3j3m"}


def run_instance(name, out_dir):
    inst = os.path.join(Job_ins.INSTANCE_DIR, name + ".txt")
    results_csv = os.path.join(out_dir, "results.csv")
    pairwise_csv = os.path.join(out_dir, f"pairwise_distances_{SIZE_TAG.get(name, name)}.csv")

    # --- job-ins: same steps as Job_ins.analyze_jle_ins_aspl + its __main__ block,
    #     except that the pairwise file name is not hard-coded to *_3j3m.csv
    n_jobs, n_machines, _ = Job_ins.read_jssp(inst)
    all_jle = Job_ins.enumerate_all_jle(n_jobs, n_machines)
    adj = Job_ins.build_jle_ins_graph(all_jle)
    Job_ins.export_pairwise_distances_upper_csv(adj, pairwise_csv)
    aspl = Job_ins.average_shortest_path_length(adj)
    print(f"[{name}] job-ins ASPL = {aspl:.6f}")
    Job_ins.append_aspl_to_csv(results_csv, name, aspl, len(all_jle))

    # --- the five other combinations: original analyze_* functions
    Job_swp.analyze_jle_swp(inst, pairwise_csv, results_csv)
    Job_rev.analyze_jle_rev(inst, pairwise_csv, results_csv)
    Ope_ins.analyze_ope_ins(inst, pairwise_csv, results_csv)
    Ope_swp.analyze_ope_swp(inst, pairwise_csv, results_csv)
    Ope_rev.analyze_ope_rev(inst, pairwise_csv, results_csv)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", nargs="+", default=list(SIZE_TAG))
    ap.add_argument("--out-dir", default=Job_ins.ASPL_DIR)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    for name in args.instances:
        run_instance(name, args.out_dir)


if __name__ == "__main__":
    main()
