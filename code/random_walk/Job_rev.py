# [EJOR curation 2026-12] path edit; see README.md
import random
from typing import List, Tuple
import pandas as pd


# -------------------------------------------------------------
# 读取 JSP 数据
# -------------------------------------------------------------
def read_jssp(filename: str):
    with open(filename) as f:
        n_jobs, n_machines = map(int, f.readline().split())
        operations = [[] for _ in range(n_jobs)]
        for j in range(n_jobs):
            line = list(map(int, f.readline().split()))
            for k in range(n_machines):
                machine = line[2 * k]
                time = line[2 * k + 1]
                operations[j].append((machine, time))
    return n_jobs, n_machines, operations


# -------------------------------------------------------------
# JLE -> OLE
# JLE: e.g., "001122..." （job id 串）
# OLE: [(job, kth_op_in_job), ...]
# -------------------------------------------------------------
def jle_to_ole(jle: List[int], n_jobs: int) -> List[Tuple[int, int]]:
    job_count = [0] * n_jobs
    ole: List[Tuple[int, int]] = []
    for j in jle:
        k = job_count[j]
        ole.append((j, k))
        job_count[j] += 1
    return ole


# -------------------------------------------------------------
# OLE -> MLE（用作 class key）
# MLE: tuple( tuple(machine_list), ... )，每台机器一个序列
# -------------------------------------------------------------
def ole_to_mle(ole: List[Tuple[int, int]], operations, n_machines: int):
    mch_lists = [[] for _ in range(n_machines)]
    for (j, k) in ole:
        machine = operations[j][k][0]
        # 注意：要求 machine 编号在 [0, n_machines-1]
        mch_lists[machine].append((j, k))
    return tuple(tuple(machine_list) for machine_list in mch_lists)


# -------------------------------------------------------------
# class_id：JLE 映射到 MLE（等价类 key）
# -------------------------------------------------------------
def class_id_from_jle(jle: List[int], n_jobs: int, operations, n_machines: int):
    ole = jle_to_ole(jle, n_jobs)
    return ole_to_mle(ole, operations, n_machines)


# -------------------------------------------------------------
# JLE reverse move
# 选 i<j，将区间 [i, j] 反转
# -------------------------------------------------------------
def jle_reverse(jle: List[int], i: int, j: int) -> List[int]:
    if i >= j:
        return jle
    arr = list(jle)
    arr[i : j + 1] = reversed(arr[i : j + 1])
    return arr


# -------------------------------------------------------------
# 随机生成可行 JLE 起点（JLE 总是可行）
# -------------------------------------------------------------
def random_feasible_jle(n_jobs: int, n_machines: int, rng: random.Random) -> List[int]:
    base = [j for j in range(n_jobs) for _ in range(n_machines)]
    rng.shuffle(base)
    return base


# -------------------------------------------------------------
# 单条 random walk：长度 walk_len
# 输出：run_lengths（连续停留在同一 class 的长度序列）
# -------------------------------------------------------------
def job_rev_random_walk_run_lengths(
    walk_len: int,
    n_jobs: int,
    n_machines: int,
    operations,
    rng: random.Random,
):
    # 起点
    state = random_feasible_jle(n_jobs, n_machines, rng)
    cid = class_id_from_jle(state, n_jobs, operations, n_machines)

    L = n_jobs * n_machines
    run_lengths: List[int] = []
    current_run = 1  # 起点算 1

    for _ in range(walk_len):
        # 随机 reverse（i < j）
        i = rng.randrange(L)
        j = rng.randrange(L)
        if i > j:
            i, j = j, i
        if i == j:
            j = (i + 1) % L  # 确保反转区间长度至少为 2
            if i > j:
                i, j = j, i

        state = jle_reverse(state, i, j)
        new_cid = class_id_from_jle(state, n_jobs, operations, n_machines)

        if new_cid == cid:
            current_run += 1
        else:
            run_lengths.append(current_run)
            cid = new_cid
            current_run = 1

    run_lengths.append(current_run)
    return run_lengths


# -------------------------------------------------------------
# 主流程：n_walks * walk_len，计算整体平均停留长度
# mean_stay_length = 所有 run 段长度的平均值
# -------------------------------------------------------------
def analyze_job_rev_stay_length(
    filename: str,
    n_walks: int = 20,
    walk_len: int = 1000,
    seed: int = 0,
):
    n_jobs, n_machines, operations = read_jssp(filename)

    # 小规模实例：直接跳过，不记录
    if n_jobs < 2 or n_machines < 2:
        return None

    rng = random.Random(seed)

    all_runs: List[int] = []
    for _ in range(n_walks):
        runs = job_rev_random_walk_run_lengths(
            walk_len=walk_len,
            n_jobs=n_jobs,
            n_machines=n_machines,
            operations=operations,
            rng=rng,
        )
        all_runs.extend(runs)

    mean_stay = sum(all_runs) / len(all_runs) if all_runs else 0.0

    return {
        "instance": filename,
        "method": "job-rev",
        "n_jobs": n_jobs,
        "n_machines": n_machines,
        "n_walks": n_walks,
        "walk_len": walk_len,
        "num_runs": len(all_runs),
        "mean_stay_length": mean_stay,
    }


# -------------------------------------------------------------
# 写入 CSV：若 instance 已存在则更新 Job-Rev 列，否则新增一行
# -------------------------------------------------------------
def append_result_to_csv(csv_path, instance_name, mean_stay):
    df = pd.read_csv(csv_path)

    if instance_name in df["Instance"].values:
        df.loc[df["Instance"] == instance_name, "Job-Rev"] = mean_stay
    else:
        new_row = {"Instance": instance_name, "Job-Rev": mean_stay}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")


# -------------------------------------------------------------
# 单文件调试
# -------------------------------------------------------------
if __name__ == "__main__":
    import os

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))  # repository root

    dataset = "abz"
    instance = "abz5.txt"
    filename = os.path.join(PROJECT_ROOT, "benchmarks", "classical", dataset, instance)

    res = analyze_job_rev_stay_length(filename, n_walks=20, walk_len=1000, seed=0)

    if res is None:
        print(f"Instance {instance} skipped (n_jobs < 2 or n_machines < 2)")
    else:
        csv_path = os.path.join(PROJECT_ROOT, "outputs", "random_walk", "results.csv")

        append_result_to_csv(
            csv_path=csv_path,
            instance_name=instance,
            mean_stay=round(res["mean_stay_length"], 4),
        )

        print(res)

