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

# 汇总 ASPL 的 CSV（按 instance 一行）
DEFAULT_RESULTS_CSV = os.path.join(ASPL_DIR, "results.csv")

# 点对最短路 CSV（按 pair 一行，六种方式六列）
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
# reverse 操作：翻转区间 [i, j]（任意两点 i<j）
# -------------------------------------------------------------
def reverse_op(s: str, i: int, j: int) -> str:
    if i >= j:
        return s
    return s[:i] + s[i:j + 1][::-1] + s[j + 1:]


# -------------------------------------------------------------
# 枚举所有 JLE（全空间）
# -------------------------------------------------------------
def enumerate_all_jle(n_jobs: int, n_machines: int):
    base = ''.join(str(j) for j in range(n_jobs) for _ in range(n_machines))
    all_jle = sorted(set(''.join(p) for p in itertools.permutations(base)))
    return all_jle


# -------------------------------------------------------------
# 构建 JLE-rev 图（无向图的邻接表）
# -------------------------------------------------------------
def build_jle_rev_graph(all_jle):
    node_set = set(all_jle)
    L = len(all_jle[0])

    adj = {s: set() for s in all_jle}

    for s in all_jle:
        for i in range(L):
            for j in range(i + 1, L):  # i<j
                s2 = reverse_op(s, i, j)
                if s2 in node_set:
                    adj[s].add(s2)
                    adj[s2].add(s)  # 无向图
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
    # 固定顺序，保证 pair 编号稳定，也避免不同运行顺序漂移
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
# 点对最短路：增量写入 CSV（保留已有列，例如之前 job-ins / job-swp）
# -------------------------------------------------------------
def export_pairwise_distances_upper_csv(adj, out_csv_path, col_name):
    required_cols = [
        "pair",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    if col_name not in required_cols[1:]:
        raise ValueError(f"col_name must be one of {required_cols[1:]}, got {col_name}")

    nodes = sorted(adj.keys())
    node_to_idx = {node: i + 1 for i, node in enumerate(nodes)}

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

        for c in required_cols:
            if c not in old_df.columns:
                old_df[c] = pd.NA
        old_df = old_df[required_cols]

        merged = old_df.merge(new_df, on="pair", how="outer", suffixes=("", "_new"))
        new_col = f"{col_name}_new"
        if new_col in merged.columns:
            merged[col_name] = merged[new_col].combine_first(merged[col_name])
            merged.drop(columns=[new_col], inplace=True)

        def pair_key(p):
            a, b = p.split("-")
            return (int(a), int(b))

        merged = merged.sort_values("pair", key=lambda s: s.map(pair_key)).reset_index(drop=True)
        df_out = merged[required_cols]
    else:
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
def append_aspl_to_results_csv(csv_path, instance_name, feasible_num, col_name, aspl_value):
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

    round_map = {c: 6 for c in cols if c not in ["Instance", "feasible num"]}
    df = df.round(round_map)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"Results CSV updated: {os.path.abspath(csv_path)}")


# -------------------------------------------------------------
# 主流程：JLE-rev entire space -> pairwise 更新 job-rev -> ASPL -> results.csv 更新 job-rev
# -------------------------------------------------------------
def analyze_jle_rev(filename, pairwise_csv_path, results_csv_path):
    n_jobs, n_machines, _operations = read_jssp(filename)

    all_jle = enumerate_all_jle(n_jobs, n_machines)
    feasible_num = len(all_jle)
    print(f"Total JLE (entire space) = {feasible_num}")

    adj = build_jle_rev_graph(all_jle)

    # 1) 点对最短路：只更新 job-rev，保留 job-ins/job-swp 等
    export_pairwise_distances_upper_csv(adj, pairwise_csv_path, col_name="job-rev")

    # 2) ASPL
    aspl = average_shortest_path_length(adj)
    print(f"JLE-rev Average Shortest Path Length (ASPL) = {aspl:.6f}")

    # 3) results.csv：只更新 job-rev，保留 job-ins/job-swp 等
    instance_name = os.path.splitext(os.path.basename(filename))[0]
    append_aspl_to_results_csv(
        results_csv_path,
        instance_name=instance_name,
        feasible_num=feasible_num,
        col_name="job-rev",
        aspl_value=aspl
    )

    return {"aspl": aspl, "feasible_num": feasible_num}


if __name__ == "__main__":
    print("Running script:", os.path.abspath(__file__))

    filename = DEFAULT_INSTANCE_FILE
    results_csv_path = DEFAULT_RESULTS_CSV
    pairwise_csv_path = DEFAULT_PAIRWISE_CSV

    analyze_jle_rev(filename, pairwise_csv_path, results_csv_path)
