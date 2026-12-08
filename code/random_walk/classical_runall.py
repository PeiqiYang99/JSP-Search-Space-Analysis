# [EJOR curation 2026-12] path edit; see README.md
import os
import pandas as pd



# -------------------------------------------------------------
# 导入四个方法：分析函数 + 写入 CSV 函数
# （与你当前四个脚本的接口保持一致）
# -------------------------------------------------------------
from Job_ins import (
    analyze_job_ins_stay_length as analyze_job_ins,
    append_result_to_csv as append_job_ins,
)
from Job_swp import (
    analyze_job_swp_stay_length as analyze_job_swp,
    append_result_to_csv as append_job_swp,
)
from Ope_ins import (
    analyze_ope_ins_stay_length as analyze_ope_ins,
    append_result_to_csv as append_ope_ins,
)
from Ope_swp import (
    analyze_ope_swp_stay_length as analyze_ope_swp,
    append_result_to_csv as append_ope_swp,
)
from Job_rev import (
    analyze_job_rev_stay_length as analyze_job_rev,
    append_result_to_csv as append_job_rev,
)

from Ope_rev import (
    analyze_ope_rev_stay_length as analyze_ope_rev,
    append_result_to_csv as append_ope_rev,
)



# -------------------------------------------------------------
# 初始化 results.csv（仅当不存在或 overwrite=True）
# -------------------------------------------------------------
def init_results_csv(csv_path: str, overwrite: bool = False):
    columns = ["Instance", "Job-Ins", "Job-Swap", "Job-Rev", "Ope-Ins", "Ope-Swap", "Ope-Rev"]
    if overwrite or (not os.path.exists(csv_path)):
        df = pd.DataFrame(columns=columns)
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"Created results CSV: {csv_path}")
    else:
        print(f"Using existing results CSV: {csv_path}")


# -------------------------------------------------------------
# 递归遍历 dataset_root 下所有 .txt 实例
# instance_key 用相对路径去掉扩展名，避免不同文件夹同名覆盖
# 例如：abz/abz6.txt -> abz/abz6
# -------------------------------------------------------------
def iter_instance_files(dataset_root: str):
    dataset_root = os.path.abspath(dataset_root)
    all_files = []
    for dirpath, _, filenames in os.walk(dataset_root):
        for fn in filenames:
            if fn.lower().endswith(".txt"):
                full_path = os.path.join(dirpath, fn)
                rel = os.path.relpath(full_path, dataset_root)
                instance_key = os.path.splitext(rel)[0]
                all_files.append((instance_key, full_path))

    all_files.sort()  # 关键：排序
    for x in all_files:
        yield x



# -------------------------------------------------------------
# 主流程：跑所有数据集、所有实例、四个方法
# 每个实例在 results.csv 中只占一行，四个方法写入四列
# -------------------------------------------------------------
def run_all():
    # 你的数据集根目录（包含各个数据集子文件夹）
    repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    dataset_root = os.environ.get("JSP_CLASSICAL_DIR", os.path.join(repo_root, "benchmarks", "classical"))

    print("dataset_root =", dataset_root, "exists =", os.path.exists(dataset_root))
    print("subdirs =", sorted(
        [d for d in os.listdir(dataset_root)
         if os.path.isdir(os.path.join(dataset_root, d))]
    ))

    # 输出 CSV
    csv_path = os.path.join(repo_root, "outputs", "random_walk", "classical results.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    OVERWRITE = False
    init_results_csv(csv_path, overwrite=OVERWRITE)

    programs = [
    ("Job-Ins", analyze_job_ins, append_job_ins),
    ("Job-Swap", analyze_job_swp, append_job_swp),
    ("Job-Rev", analyze_job_rev, append_job_rev),   # ← 新增

    ("Ope-Ins", analyze_ope_ins, append_ope_ins),
    ("Ope-Swap", analyze_ope_swp, append_ope_swp),
    ("Ope-Rev", analyze_ope_rev, append_ope_rev),   # ← 新增
]


    total = 0
    for instance_key, full_path in iter_instance_files(dataset_root):
        total += 1
        print(f"\n===== Instance: {instance_key} | File: {full_path} =====")

        for col_name, analyze_func, append_func in programs:
            print(f"--- Running {col_name} ---")
            res = analyze_func(full_path)

            mean_val = round(res["mean_stay_length"], 4)

            # 这里 append_func 负责：如果 instance 行存在则更新对应列，否则新增一行
            append_func(csv_path, instance_key, mean_val)


    print(f"\nDONE. Processed {total} instances.")
    print(f"Results saved to: {csv_path}")


# -------------------------------------------------------------
# MAIN
# -------------------------------------------------------------
if __name__ == "__main__":
    run_all()
