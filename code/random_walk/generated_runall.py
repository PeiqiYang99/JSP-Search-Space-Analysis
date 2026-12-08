# [EJOR curation 2026-12] path edit; see README.md
import os
import pandas as pd

# -------------------------------------------------------------
# 导入六个方法：分析函数 + 写入 CSV 函数
# -------------------------------------------------------------
from Job_ins import (
    analyze_job_ins_stay_length as analyze_job_ins,
    append_result_to_csv as append_job_ins,
)
from Job_swp import (
    analyze_job_swp_stay_length as analyze_job_swp,
    append_result_to_csv as append_job_swp,
)
from Job_rev import (
    analyze_job_rev_stay_length as analyze_job_rev,
    append_result_to_csv as append_job_rev,
)

from Ope_ins import (
    analyze_ope_ins_stay_length as analyze_ope_ins,
    append_result_to_csv as append_ope_ins,
)
from Ope_swp import (
    analyze_ope_swp_stay_length as analyze_ope_swp,
    append_result_to_csv as append_ope_swp,
)
from Ope_rev import (
    analyze_ope_rev_stay_length as analyze_ope_rev,
    append_result_to_csv as append_ope_rev,
)


METHOD_COLS = ["Job-Ins", "Job-Swap", "Job-Rev", "Ope-Ins", "Ope-Swap", "Ope-Rev"]


def read_sizes_only(filename: str):
    """只读第一行规模：n_jobs n_machines"""
    with open(filename, "r") as f:
        n_jobs, n_machines = map(int, f.readline().split())
    return n_jobs, n_machines


# -------------------------------------------------------------
# 读取 CSV 进度：哪些实例已完成 / 哪些列已存在
# -------------------------------------------------------------
def load_progress(csv_path: str):
    """
    返回：
      done_instances: set，6列都已填完的 instance
      existing: dict[instance_key] = set(已存在的列名)
    """
    if not os.path.exists(csv_path):
        return set(), {}

    try:
        df = pd.read_csv(csv_path, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        return set(), {}

    if df.empty or "Instance" not in df.columns:
        return set(), {}

    existing = {}
    done_instances = set()

    for _, row in df.iterrows():
        inst = str(row["Instance"])
        filled = set()

        for c in METHOD_COLS:
            if c in df.columns:
                val = row[c]
                if not pd.isna(val):
                    filled.add(c)

        existing[inst] = filled
        if len(filled) == len(METHOD_COLS):
            done_instances.add(inst)

    return done_instances, existing


# -------------------------------------------------------------
# 初始化 results.csv（仅当不存在或 overwrite=True）
# -------------------------------------------------------------
def init_results_csv(csv_path: str, overwrite: bool = False):
    columns = ["Instance"] + METHOD_COLS

    if overwrite or (not os.path.exists(csv_path)):
        df = pd.DataFrame(columns=columns)
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"Created results CSV: {csv_path}")
    else:
        print(f"Using existing results CSV: {csv_path}")


# -------------------------------------------------------------
# 递归遍历 dataset_root 下所有 .txt 实例（排序保证稳定顺序）
# -------------------------------------------------------------
def iter_instance_files(dataset_root: str):
    dataset_root = os.path.abspath(dataset_root)
    all_files = []

    for dirpath, _, filenames in os.walk(dataset_root):
        for fn in filenames:
            if fn.lower().endswith(".txt"):
                full_path = os.path.join(dirpath, fn)
                rel = os.path.relpath(full_path, dataset_root)
                instance_key = os.path.splitext(rel)[0]  # 去掉 .txt
                all_files.append((instance_key, full_path))

    all_files.sort()
    for x in all_files:
        yield x


# -------------------------------------------------------------
# 主流程：自动续跑（跳过已完成，补齐缺失列）
# -------------------------------------------------------------
def run_all():
    repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    dataset_root = os.environ.get("JSP_GENERATED_DIR", os.path.join(repo_root, "benchmarks", "generated"))
    csv_path = os.path.join(repo_root, "outputs", "random_walk", "generated results.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    print("dataset_root =", dataset_root, "exists =", os.path.exists(dataset_root))
    if os.path.exists(dataset_root):
        print(
            "subdirs =",
            sorted([d for d in os.listdir(dataset_root) if os.path.isdir(os.path.join(dataset_root, d))]),
        )

    OVERWRITE = False
    init_results_csv(csv_path, overwrite=OVERWRITE)

    # ✅ 关键：在 run_all 内加载进度，保证作用域可用
    done_instances, existing = load_progress(csv_path)
    print(f"Resume mode: {len(done_instances)} instances already fully done.")
    print(f"Resume mode: {len(existing)} instances have partial/complete records.")

    programs = [
        ("Job-Ins", analyze_job_ins, append_job_ins),
        ("Job-Swap", analyze_job_swp, append_job_swp),
        ("Job-Rev", analyze_job_rev, append_job_rev),
        ("Ope-Ins", analyze_ope_ins, append_ope_ins),
        ("Ope-Swap", analyze_ope_swp, append_ope_swp),
        ("Ope-Rev", analyze_ope_rev, append_ope_rev),
    ]

    skip_sizes = {5, 15}
    total_seen = 0
    total_run_instances = 0

    for instance_key, full_path in iter_instance_files(dataset_root):
        total_seen += 1
        print(f"\n===== Instance: {instance_key} | File: {full_path} =====")

        # 已完全完成则跳过
        if instance_key in done_instances:
            print("===== Already done (all 6 cols), skip. =====")
            continue

        # 读取规模并过滤
        n_jobs, n_machines = read_sizes_only(full_path)
        if (n_jobs < 2 or n_machines < 2 or n_jobs in skip_sizes or n_machines in skip_sizes):
            print(f"===== Skipped instance (n_jobs={n_jobs}, n_machines={n_machines}) =====")
            continue

        total_run_instances += 1

        # 已存在列（只补缺失）
        already_cols = existing.get(instance_key, set())

        for col_name, analyze_func, append_func in programs:
            if col_name in already_cols:
                print(f"--- {col_name} already exists, skip ---")
                continue

            print(f"--- Running {col_name} ---")
            try:
                res = analyze_func(full_path)
            except Exception as e:
                print(f"!!! Error in {col_name} for {instance_key}: {e}")
                continue

            if res is None:
                print(f"--- Skipped {col_name} (analyze returned None) ---")
                continue

            mean_val = round(res["mean_stay_length"], 4)
            append_func(csv_path, instance_key, mean_val)

            # 更新内存进度，避免同一次运行里重复跑
            already_cols.add(col_name)
            existing[instance_key] = already_cols
            if len(already_cols) == len(METHOD_COLS):
                done_instances.add(instance_key)

    print(f"\nDONE. Seen {total_seen} files, ran {total_run_instances} eligible instances.")
    print(f"Results saved to: {csv_path}")


if __name__ == "__main__":
    run_all()
