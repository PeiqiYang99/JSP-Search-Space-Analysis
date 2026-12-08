# [EJOR curation 2026-12] path edit; see README.md
import itertools
from collections import deque
import pandas as pd
import os


# =========================
# 全局路径配置：只改这里
# =========================
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
INSTANCE_DIR = os.path.join(_REPO_ROOT, "benchmarks", "small_instances", "aspl")
ASPL_DIR = os.path.join(_REPO_ROOT, "outputs", "average_shortest_path")  # output directory
DEFAULT_INSTANCE_FILE = os.path.join(INSTANCE_DIR, "3-job-3-machine.txt")

# 汇总 ASPL（每个 instance 一行）
DEFAULT_RESULTS_CSV = os.path.join(ASPL_DIR, "results.csv")

# 点对最短路（每个 pair 一行，6 列方式）
DEFAULT_PAIRWISE_CSV = os.path.join(ASPL_DIR, "pairwise_distances_3j3m.csv")


# -------------------------------------------------------------
# 读取 JSP 数据（这里只用到 n_jobs, n_machines）
# -------------------------------------------------------------
def read_jssp(filename: str):
    with open(filename) as f:
        n_jobs, n_machines = map(int, f.readline().split())
    return n_jobs, n_machines


# -------------------------------------------------------------
# 将“job 序列”映射为 OPE 序列 (j,k)
# -------------------------------------------------------------
def jobseq_to_ope(job_seq, n_jobs: int):
    cnt = [0] * n_jobs
    ope = []
    for j in job_seq:
        k = cnt[j]
        ope.append((j, k))
        cnt[j] += 1
    return tuple(ope)  # hash key


# -------------------------------------------------------------
# 枚举所有可行 OPE（全空间）
# 注意：itertools.permutations + set 去重，小规模可用
# -------------------------------------------------------------
def enumerate_all_ope(n_jobs: int, n_machines: int):
    base = tuple(j for j in range(n_jobs) for _ in range(n_machines))
    all_jobseq = set(itertools.permutations(base))
    all_ope = [jobseq_to_ope(seq, n_jobs) for seq in all_jobseq]
    all_ope.sort()
    return all_ope


# -------------------------------------------------------------
# ope-ins move: 把 ope[i] 移到位置 j
# -------------------------------------------------------------
def ope_insert(ope, i: int, j: int):
    if i == j:
        return ope
    arr = list(ope)
    val = arr.pop(i)
    arr.insert(j, val)
    return tuple(arr)


# -------------------------------------------------------------
# 构建 OPE-ins 图（无向图邻接表）
# 邻居：任意 i!=j 的 insertion，但必须仍为可行 OPE（node_set 过滤）
# -------------------------------------------------------------
def build_ope_ins_graph(all_ope):
    node_set = set(all_ope)
    L = len(all_ope[0])

    adj = {s: set() for s in all_ope}

    for s in all_ope:
        for i in range(L):
            for j in range(L):
                if i == j:
                    continue
                s2 = ope_insert(s, i, j)
                if s2 in node_set:
                    adj[s].add(s2)
                    adj[s2].add(s)
    return adj


# -------------------------------------------------------------
# BFS：从 start 出发到所有节点的最短距离
# -------------------------------------------------------------
def bfs_all_distances(adj, start):
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


# -------------------------------------------------------------
# 计算 ASPL（联通无向图）
# -------------------------------------------------------------
def average_shortest_path_length(adj):
    nodes = sorted(adj.keys())  # 固定顺序
    n = len(nodes)
    if n <= 1:
        return 0.0

    total = 0
    pair_count = 0

    for idx, u in enumerate(nodes):
        dist = bfs_all_distances(adj, u)
        if len(dist) != n:
            raise RuntimeError("Graph is disconnected under current definition.")

        for v in nodes[idx + 1:]:
            total += dist[v]
            pair_count += 1

    return total / pair_count if pair_count > 0 else 0.0


# -------------------------------------------------------------
# 点对最短路：增量写入 CSV（保留已有列）
# -------------------------------------------------------------
def export_pairwise_distances_upper_csv(adj, out_csv_path, col_name):
    """
    增量导出点对最短路到 CSV（保留已存在的其它列）：
    - 第一列 pair: "1-2"（只保留 i<j）
    - 列: job-ins, job-swp, job-rev, ope-ins, ope-swp, ope-rev
    - 本次只更新 col_name（这里用 "ope-ins"）
    """
    required_cols = [
        "pair",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    if col_name not in required_cols[1:]:
        raise ValueError(f"col_name must be one of {required_cols[1:]}, got {col_name}")

    nodes = sorted(adj.keys())  # 固定顺序，保证编号稳定
    node_to_idx = {node: i + 1 for i, node in enumerate(nodes)}

    # 本次新计算的 pair -> distance
    new_rows = []
    for i, u in enumerate(nodes):
        dist = bfs_all_distances(adj, u)
        for v in nodes[i + 1:]:
            a = node_to_idx[u]
            b = node_to_idx[v]
            pair = f"{a}-{b}"
            new_rows.append({"pair": pair, col_name: dist[v]})

    new_df = pd.DataFrame(new_rows)

    os.makedirs(os.path.dirname(out_csv_path), exist_ok=True)

    if os.path.exists(out_csv_path):
        old_df = pd.read_csv(out_csv_path)

        # 补齐缺列
        for c in required_cols:
            if c not in old_df.columns:
                old_df[c] = pd.NA
        old_df = old_df[required_cols]

        merged = old_df.merge(new_df, on="pair", how="outer", suffixes=("", "_new"))
        new_col = f"{col_name}_new"
        if new_col in merged.columns:
            merged[col_name] = merged[new_col].combine_first(merged[col_name])
            merged.drop(columns=[new_col], inplace=True)

        # 排序：按 pair 数字
        def pair_key(p):
            a, b = p.split("-")
            return (int(a), int(b))

        merged = merged.sort_values("pair", key=lambda s: s.map(pair_key)).reset_index(drop=True)
        df_out = merged[required_cols]
    else:
        # 新建文件：其它列 NA，只填当前列
        df_out = pd.DataFrame({"pair": new_df["pair"]})
        for c in required_cols[1:]:
            df_out[c] = pd.NA
        df_out[col_name] = new_df[col_name]

        def pair_key(p):
            a, b = p.split("-")
            return (int(a), int(b))

        df_out = df_out.sort_values("pair", key=lambda s: s.map(pair_key)).reset_index(drop=True)

    df_out.to_csv(out_csv_path, index=False, encoding="utf-8-sig")
    print(f"Pairwise distance CSV updated: {os.path.abspath(out_csv_path)}")


# -------------------------------------------------------------
# results.csv：增量更新某一列（保留之前所有列数据）
# -------------------------------------------------------------
def append_aspl_to_results_csv(csv_path: str, instance_name: str, feasible_num: int, col_name: str, value: float):
    cols = [
        "Instance", "feasible num",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    if col_name not in cols:
        raise ValueError(f"col_name must be one of {cols}, got {col_name}")

    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(columns=cols)

    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA

    mask = df["Instance"].astype(str) == str(instance_name)
    if mask.any():
        df.loc[mask, col_name] = float(value)
        # feasible num 若为空就补上
        if df.loc[mask, "feasible num"].isna().any():
            df.loc[mask, "feasible num"] = int(feasible_num)
    else:
        row = {c: pd.NA for c in cols}
        row["Instance"] = instance_name
        row["feasible num"] = int(feasible_num)
        row[col_name] = float(value)
        df.loc[len(df)] = row

    round_map = {c: 6 for c in cols if c not in ["Instance", "feasible num"]}
    df = df.round(round_map)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"Results CSV updated: {os.path.abspath(csv_path)}")


# -------------------------------------------------------------
# 主流程：OPE-ins entire space -> pairwise 更新 ope-ins -> ASPL -> results.csv 更新 ope-ins
# -------------------------------------------------------------
def analyze_ope_ins(filename: str, pairwise_csv_path: str, results_csv_path: str):
    n_jobs, n_machines = read_jssp(filename)

    all_ope = enumerate_all_ope(n_jobs, n_machines)
    feasible_num = len(all_ope)
    print(f"Total OPE feasible solutions (entire space) = {feasible_num}")

    adj = build_ope_ins_graph(all_ope)

    # 1) 更新两点间最短路数据到 pairwise CSV（只更新 ope-ins 列）
    export_pairwise_distances_upper_csv(adj, pairwise_csv_path, col_name="ope-ins")

    # 2) 计算 ASPL
    aspl = average_shortest_path_length(adj)
    print(f"OPE-ins Average Shortest Path Length (ASPL) = {aspl:.6f}")

    # 3) 更新 results.csv 的 ope-ins 列
    instance_name = os.path.splitext(os.path.basename(filename))[0]
    append_aspl_to_results_csv(
        results_csv_path,
        instance_name=instance_name,
        feasible_num=feasible_num,
        col_name="ope-ins",
        value=aspl
    )

    return {"aspl": aspl, "feasible_num": feasible_num}


if __name__ == "__main__":
    print("Running script:", os.path.abspath(__file__))

    filename = DEFAULT_INSTANCE_FILE
    results_csv = DEFAULT_RESULTS_CSV
    pairwise_csv = DEFAULT_PAIRWISE_CSV

    analyze_ope_ins(filename, pairwise_csv, results_csv)
