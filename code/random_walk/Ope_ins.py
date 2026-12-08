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
# OLE 是否满足 precedence（合法的 operation list encoding）
# 规则：同一 job 的 (j,0),(j,1),... 必须按顺序出现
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
# 每台机器一个操作序列
# -------------------------------------------------------------
def ole_to_mle(ole: List[Tuple[int, int]], operations, n_machines: int):
    mch_lists = [[] for _ in range(n_machines)]
    for (j, k) in ole:
        machine = operations[j][k][0]
        mch_lists[machine].append((j, k))
    return tuple(tuple(machine_list) for machine_list in mch_lists)


# -------------------------------------------------------------
# OLE insertion move: 把 ole[i] 移到位置 j
# -------------------------------------------------------------
def ole_insert(ole: List[Tuple[int, int]], i: int, j: int) -> List[Tuple[int, int]]:
    if i == j:
        return ole
    arr = list(ole)
    val = arr.pop(i)
    arr.insert(j, val)
    return arr


# -------------------------------------------------------------
# 随机生成一个合法 OLE 起点
# 简单做法：对每个 job 固定顺序 (j,0)...(j,m-1)，然后打乱“job 的出现次序”
# 这样一定合法（因为每个 job 内的 k 顺序不会被打乱）
# -------------------------------------------------------------
def random_feasible_ole(n_jobs: int, n_machines: int, rng: random.Random) -> List[Tuple[int, int]]:
    # 生成一个随机 job 序列，每个 job 出现 n_machines 次
    job_seq = [j for j in range(n_jobs) for _ in range(n_machines)]
    rng.shuffle(job_seq)

    # 将 job_seq 映射为 (j, kth) 形成合法 OLE
    cnt = [0] * n_jobs
    ole: List[Tuple[int, int]] = []
    for j in job_seq:
        k = cnt[j]
        ole.append((j, k))
        cnt[j] += 1
    return ole  # 一定合法


# -------------------------------------------------------------
# 单条 random walk：ope-ins（只接受 precedence 可行的 insertion）
# 输出：run_lengths（连续停留在同一 MLE class 的长度序列）
# -------------------------------------------------------------
def ope_ins_random_walk_run_lengths(
    walk_len: int,
    n_jobs: int,
    n_machines: int,
    operations,
    rng: random.Random,
    max_trials_per_step: int = 5000,  # 防止极端情况下死循环
):
    state = random_feasible_ole(n_jobs, n_machines, rng)
    cid = ole_to_mle(state, operations, n_machines)

    L = n_jobs * n_machines
    run_lengths = []
    current_run = 1  # 起点算 1

    for _ in range(walk_len):
        # 反复采样 insertion，直到得到一个 precedence 可行的邻居
        # （等价于你 job-ins 里“找第一个可行邻居”那类做法）
        for _trial in range(max_trials_per_step):
            i = rng.randrange(L)
            j = rng.randrange(L - 1)
            if j >= i:
                j += 1

            cand = ole_insert(state, i, j)

            # 只接受可行邻居（保持 precedence）
            if is_valid_ole(cand):
                state = cand
                break
        else:
            # 如果实在找不到（理论上很少），就保持不动（或你也可以重启）
            # 这里选择保持不动，确保 walk_len 步数不变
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
def analyze_ope_ins_stay_length(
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
        runs = ope_ins_random_walk_run_lengths(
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
        "method": "ope-ins",
        "n_jobs": n_jobs,
        "n_machines": n_machines,
        "n_walks": n_walks,
        "walk_len": walk_len,
        "num_runs": len(all_runs),
        "mean_stay_length": mean_stay,
    }


# -------------------------------------------------------------
# CSV：若 instance 行已存在则更新 Ope-Ins 列，否则新增
#（符合你之前“按 instance 更新列”的需求）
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
    _upsert_to_csv(csv_path, instance_name, "Ope-Ins", mean_stay)


# -------------------------------------------------------------
# 运行（单文件调试用）
# -------------------------------------------------------------
if __name__ == "__main__":
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))  # repository root

    dataset = "abz"
    instance = "abz5.txt"
    filename = os.path.join(PROJECT_ROOT, "benchmarks", "classical", dataset, instance)

    res = analyze_ope_ins_stay_length(filename, n_walks=20, walk_len=1000, seed=0)
    

    if res is None:
        print(f"Instance {instance} skipped (n_jobs < 2 or n_machines < 2)")
    else:
        csv_path = os.path.join(PROJECT_ROOT, "outputs", "random_walk", "results.csv")

        append_result_to_csv(
        csv_path,
        instance,
        round(res["mean_stay_length"], 4)    
        )
        print(res)

