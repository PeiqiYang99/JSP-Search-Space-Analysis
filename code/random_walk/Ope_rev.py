# [EJOR curation 2026-12] path edit; see README.md
import random
from typing import List, Tuple
import pandas as pd
import os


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
# OLE 是否满足 precedence（合法 operation list encoding）
# -------------------------------------------------------------
def is_valid_ole(ole: List[Tuple[int, int]]) -> bool:
    seen = set()
    for (j, k) in ole:
        if k > 0 and (j, k - 1) not in seen:
            return False
        seen.add((j, k))
    return True


# -------------------------------------------------------------
# OLE -> MLE（等价类 key）
# -------------------------------------------------------------
def ole_to_mle(ole: List[Tuple[int, int]], operations, n_machines: int):
    mch_lists = [[] for _ in range(n_machines)]
    for (j, k) in ole:
        machine = operations[j][k][0]
        mch_lists[machine].append((j, k))
    return tuple(tuple(machine_list) for machine_list in mch_lists)


# -------------------------------------------------------------
# 随机生成一个合法 OLE 起点
#（先随机 job 序列，再映射为 (j,k)）
# -------------------------------------------------------------
def random_feasible_ole(n_jobs: int, n_machines: int, rng: random.Random) -> List[Tuple[int, int]]:
    job_seq = [j for j in range(n_jobs) for _ in range(n_machines)]
    rng.shuffle(job_seq)

    cnt = [0] * n_jobs
    ole: List[Tuple[int, int]] = []
    for j in job_seq:
        k = cnt[j]
        ole.append((j, k))
        cnt[j] += 1
    return ole  # 一定合法


# -------------------------------------------------------------
# OLE reverse move: 反转区间 [i, j]（i < j）
# -------------------------------------------------------------
def ole_reverse(ole: List[Tuple[int, int]], i: int, j: int) -> List[Tuple[int, int]]:
    if i >= j:
        return ole
    arr = list(ole)
    arr[i : j + 1] = reversed(arr[i : j + 1])
    return arr


# -------------------------------------------------------------
# 单条 random walk：ope-rev（只接受 precedence 可行的 reverse）
# 输出：run_lengths（连续停留在同一 MLE class 的长度序列）
# -------------------------------------------------------------
def ope_rev_random_walk_run_lengths(
    walk_len: int,
    n_jobs: int,
    n_machines: int,
    operations,
    rng: random.Random,
    max_trials_per_step: int = 5000,  # 防止极端情况下无限重抽
):
    state = random_feasible_ole(n_jobs, n_machines, rng)
    cid = ole_to_mle(state, operations, n_machines)

    L = n_jobs * n_machines
    run_lengths = []
    current_run = 1  # 起点算 1

    for _ in range(walk_len):
        # 反复采样 reverse，直到得到 precedence 可行的邻居
        for _trial in range(max_trials_per_step):
            i = rng.randrange(L)
            j = rng.randrange(L)
            if i > j:
                i, j = j, i
            if i == j:
                # 确保区间长度至少为 2
                j = (i + 1) % L
                if i > j:
                    i, j = j, i

            cand = ole_reverse(state, i, j)

            # 只接受可行邻居（保持 precedence）
            if is_valid_ole(cand):
                state = cand
                break
        else:
            # 极少数情况下找不到可行 reverse：保持不动以确保步数仍为 walk_len
            pass

        new_cid = ole_to_mle(state, operations, n_machines)

        if new_cid == cid:
            current_run += 1
        else:
            run_lengths.append(current_run)
            cid = new_cid
            current_run = 1

    run_lengths.append(current_run)
    return run_lengths


# -------------------------------------------------------------
# 主流程：n_walks * walk_len，统计 mean stay length（按 run 段平均）
# -------------------------------------------------------------
def analyze_ope_rev_stay_length(
    filename: str,
    n_walks: int = 20,
    walk_len: int = 1000,
    seed: int = 0,
):
    n_jobs, n_machines, operations = read_jssp(filename)

    if n_jobs < 2 or n_machines < 2:
        return None

    rng = random.Random(seed)

    all_runs = []
    for _ in range(n_walks):
        runs = ope_rev_random_walk_run_lengths(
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
        "method": "ope-rev",
        "n_jobs": n_jobs,
        "n_machines": n_machines,
        "n_walks": n_walks,
        "walk_len": walk_len,
        "num_runs": len(all_runs),
        "mean_stay_length": mean_stay,
    }


# -------------------------------------------------------------
# CSV：若 instance 行已存在则更新列，否则新增
# -------------------------------------------------------------
def _upsert_to_csv(csv_path: str, instance_name: str, column_name: str, value):
    df = pd.read_csv(csv_path)

    if instance_name in df["Instance"].values:
        df.loc[df["Instance"] == instance_name, column_name] = value
    else:
        new_row = {"Instance": instance_name, column_name: value}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")


def append_result_to_csv(csv_path: str, instance_name: str, mean_stay):
    _upsert_to_csv(csv_path, instance_name, "Ope-Rev", mean_stay)


# -------------------------------------------------------------
# 运行（单文件调试用）
# -------------------------------------------------------------
if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))  # repository root

    dataset = "abz"
    instance = "abz5.txt"
    filename = os.path.join(PROJECT_ROOT, "benchmarks", "classical", dataset, instance)

    res = analyze_ope_rev_stay_length(filename, n_walks=20, walk_len=1000, seed=0)

    if res is None:
        print(f"Instance {instance} skipped (n_jobs < 2 or n_machines < 2)")
    else:
        csv_path = os.path.join(PROJECT_ROOT, "outputs", "random_walk", "results.csv")

        append_result_to_csv(
            csv_path,
            instance,
            round(res["mean_stay_length"], 4),
        )
        print(res)
