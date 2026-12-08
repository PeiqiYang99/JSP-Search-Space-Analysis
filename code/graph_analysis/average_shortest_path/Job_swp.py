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

# ASPL 汇总表（按 Instance 一行）
DEFAULT_RESULTS_CSV = os.path.join(ASPL_DIR, "results.csv")

# 点对最短路表（按 pair 一行，6 种方式 6 列）
DEFAULT_PAIRWISE_CSV = os.path.join(ASPL_DIR, "pairwise_distances_3j3m.csv")


# -------------------------------------------------------------
# 读取 JSP 数据（如 abz5 / small1.txt）
# -------------------------------------------------------------
def read_jssp(filename):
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
# swap 操作：交换位置 i 与 j
# -------------------------------------------------------------
def swap_op(s: str, i: int, j: int) -> str:
    if i == j:
        return s
    s_list = list(s)
    s_list[i], s_list[j] = s_list[j], s_list[i]
    return ''.join(s_list)


# -------------------------------------------------------------
# 枚举所有 JLE（全空间）
# -------------------------------------------------------------
def enumerate_all_jle(n_jobs: int, n_machines: int):
    base = ''.join(str(j) for j in range(n_jobs) for _ in range(n_machines))
    all_jle = sorted(set(''.join(p) for p in itertools.permutations(base)))
    return all_jle


# -------------------------------------------------------------
# 构建 JLE-swp 图（无向图邻接表）
# 任意两点 swap
# -------------------------------------------------------------
def build_jle_swp_graph(all_jle):
    node_set = set(all_jle)
    L = len(all_jle[0])

    adj = {s: set() for s in all_jle}

    for s in all_jle:
        for i in range(L):
            for j in range(i + 1, L):   # i<j 即可避免重复
                s2 = swap_op(s, i, j)
                if s2 in node_set:
                    adj[s].add(s2)
                    adj[s2].add(s)
                else:
                    raise RuntimeError(f"Neighbor not in node set: {s2}")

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
    # 固定顺序，避免不同运行编号漂移（也利于 pairwise 的稳定）
    nodes = sorted(adj.keys())
    n = len(nodes)
    if n <= 1:
        return 0.0

    total = 0
    pair_count = 0

    for idx, u in enumerate(nodes):
        dist = bfs_all_distances(adj, u)
        if len(dist) != n:
            missing = n - len(dist)
            raise RuntimeError(
                f"Graph appears disconnected from node {u}. Missing {missing} nodes."
            )

        for v in nodes[idx + 1:]:
            total += dist[v]
            pair_count += 1

    return total / pair_count if pair_count > 0 else 0.0


# -------------------------------------------------------------
# 点对最短路：增量写入 CSV（保留已有列，例如之前 job-ins 的结果）
# -------------------------------------------------------------
def export_pairwise_distances_upper_csv(adj, out_csv_path, col_name):
    """
    增量导出点对最短路到 CSV（保留已存在的其它列）：
    - 第一列 pair: "1-2"（只保留 i<j）
    - 列: job-ins, job-swp, job-rev, ope-ins, ope-swp, ope-rev
    - 本次只更新 col_name 对应列（例如 "job-swp"）
    """
    required_cols = [
        "pair",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    if col_name not in required_cols[1:]:
        raise ValueError(f"col_name must be one of {required_cols[1:]}, got {col_name}")

    # 固定 nodes 顺序，保证编号稳定（非常重要）
    nodes = sorted(adj.keys())
    node_to_idx = {node: i + 1 for i, node in enumerate(nodes)}

    # 本次计算得到的 pair->distance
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

        # 排序（按 pair 数字）
        def pair_key(p):
            a, b = p.split("-")
            return (int(a), int(b))

        merged = merged.sort_values("pair", key=lambda s: s.map(pair_key)).reset_index(drop=True)
        df_out = merged[required_cols]
    else:
        # 新建文件：其余列 NA，只填当前列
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
# ASPL 汇总写入 results.csv（保留已有其它列）
# -------------------------------------------------------------
def append_aspl_to_results_csv(csv_path, instance_name, feasible_num, col_name, aspl_value):
    """
    results.csv: 每个 instance 一行
    列: Instance, feasible num, job-ins, job-swp, job-rev, ope-ins, ope-swp, ope-rev
    本次只更新 col_name（例如 job-swp）和 feasible num（若为空）
    """
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    cols = [
        "Instance", "feasible num",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    if col_name not in cols:
        raise ValueError(f"col_name must be one of {cols}, got {col_name}")

    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(columns=cols)

    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA

    # 找行
    mask = df["Instance"].astype(str) == str(instance_name)
    if mask.any():
        df.loc[mask, col_name] = float(aspl_value)
        # feasible num 若为空就补上
        if df.loc[mask, "feasible num"].isna().any():
            df.loc[mask, "feasible num"] = int(feasible_num)
    else:
        row = {c: pd.NA for c in cols}
        row["Instance"] = instance_name
        row["feasible num"] = int(feasible_num)
        row[col_name] = float(aspl_value)
        df.loc[len(df)] = row

    # round 仅对数值列
    round_map = {c: 6 for c in cols if c not in ["Instance", "feasible num"]}
    df = df.round(round_map)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"Results CSV updated: {os.path.abspath(csv_path)}")


# -------------------------------------------------------------
# 主流程：JLE-swp entire space -> pairwise -> ASPL -> results.csv
# -------------------------------------------------------------
def analyze_jle_swp(filename, pairwise_csv_path, results_csv_path):
    n_jobs, n_machines, _operations = read_jssp(filename)
    all_jle = enumerate_all_jle(n_jobs, n_machines)
    feasible_num = len(all_jle)

    print(f"Total JLE (entire space) = {feasible_num}")

    adj = build_jle_swp_graph(all_jle)

    # 1) 增量写入点对最短路（保留已有 job-ins 等列）
    export_pairwise_distances_upper_csv(adj, pairwise_csv_path, col_name="job-swp")

    # 2) 计算 ASPL
    aspl = average_shortest_path_length(adj)
    print(f"JLE-swp Average Shortest Path Length (ASPL) = {aspl:.6f}")

    # 3) 写入 results.csv（保留已有 job-ins 等列）
    instance_name = os.path.splitext(os.path.basename(filename))[0]
    append_aspl_to_results_csv(
        results_csv_path,
        instance_name=instance_name,
        feasible_num=feasible_num,
        col_name="job-swp",
        aspl_value=aspl
    )

    return {"aspl": aspl, "feasible_num": feasible_num}


if __name__ == "__main__":
    print("Running script:", os.path.abspath(__file__))

    filename = DEFAULT_INSTANCE_FILE
    pairwise_csv = DEFAULT_PAIRWISE_CSV
    results_csv = DEFAULT_RESULTS_CSV

    analyze_jle_swp(filename, pairwise_csv, results_csv)
