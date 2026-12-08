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
DEFAULT_CSV_FILE = os.path.join(ASPL_DIR, "results.csv")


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
# insertion 操作：将位置 i 的元素插入到位置 j
# -------------------------------------------------------------
def insert_op(s: str, i: int, j: int) -> str:
    if i == j:
        return s
    s_list = list(s)
    val = s_list[i]
    if i < j:
        for k in range(i, j):
            s_list[k] = s_list[k + 1]
    else:
        for k in range(i, j, -1):
            s_list[k] = s_list[k - 1]
    s_list[j] = val
    return ''.join(s_list)


# -------------------------------------------------------------
# 枚举所有 JLE（全空间）
# -------------------------------------------------------------
def enumerate_all_jle(n_jobs: int, n_machines: int):
    base = ''.join(str(j) for j in range(n_jobs) for _ in range(n_machines))
    all_jle = sorted(set(''.join(p) for p in itertools.permutations(base)))
    return all_jle


# -------------------------------------------------------------
# 构建 JLE-ins 图（无向图的邻接表）
# -------------------------------------------------------------
def build_jle_ins_graph(all_jle):
    node_set = set(all_jle)
    L = len(all_jle[0])

    adj = {s: set() for s in all_jle}

    for s in all_jle:
        for i in range(L):
            for j in range(L):
                if i == j:
                    continue
                s2 = insert_op(s, i, j)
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
    nodes = list(adj.keys())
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
# 写入 CSV：第一列 Instance，后续列 job-ins / job-swp / job-rev / ope-*
# 目前只写 job-ins
# -------------------------------------------------------------
def append_aspl_to_csv(csv_path, instance_name, aspl_job_ins, feasible_num):
    # 确保 ASPL 目录存在（即使已存在也无害）
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)

    # 读/建表
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(columns=[
            "Instance", "feasible num",
            "job-ins", "job-swp", "job-rev",
            "ope-ins", "ope-swp", "ope-rev"
        ])

    # 补列（确保未来扩展时不报错）
    required_cols = [
        "Instance", "feasible num",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ]
    for c in required_cols:
        if c not in df.columns:
            df[c] = pd.NA

    # 写入/更新
    if "Instance" not in df.columns:
        df["Instance"] = pd.NA

    if instance_name in df["Instance"].astype(str).values:
        df.loc[df["Instance"].astype(str) == str(instance_name), "job-ins"] = float(aspl_job_ins)
    else:
        df.loc[len(df)] = {
            "Instance": instance_name,
            "feasible num": int(feasible_num),
            "job-ins": float(aspl_job_ins),
            "job-swp": pd.NA,
            "job-rev": pd.NA,
            "ope-ins": pd.NA,
            "ope-swp": pd.NA,
            "ope-rev": pd.NA
        }

    df = df.round({"job-ins": 6})
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    print(f"CSV updated: {os.path.abspath(csv_path)}")


# -------------------------------------------------------------
# 主流程：JLE-ins entire space -> ASPL -> CSV
# -------------------------------------------------------------
def analyze_jle_ins_aspl(filename):
    n_jobs, n_machines, _operations = read_jssp(filename)

    all_jle = enumerate_all_jle(n_jobs, n_machines)
    feasible_num = len(all_jle) 
    print(f"Total JLE (entire space) = {len(all_jle)}")

    adj = build_jle_ins_graph(all_jle)

    out_pairs_csv = os.path.join(ASPL_DIR, "pairwise_distances_3j3m.csv")
    export_pairwise_distances_upper_csv(adj, out_pairs_csv)

    aspl = average_shortest_path_length(adj)
    print(f"JLE-ins Average Shortest Path Length (ASPL) = {aspl:.6f}")

    return {"aspl": aspl,
    "feasible_num": feasible_num}


def export_pairwise_distances_upper_csv(adj, out_csv_path):
    """
    输出“点对最短路”到一个新 CSV：
    - 第一列: pair 形如 "1-2"（只保留 i<j，避免 2-1 重复）
    - 列: job-ins, job-swp, job-rev, ope-ins, ope-swp, ope-rev
    - 目前只填 job-ins，其它列为 NA
    """
    nodes = list(adj.keys())
    n = len(nodes)

    # 给每个节点一个序号（1..n）
    node_to_idx = {node: i + 1 for i, node in enumerate(nodes)}

    rows = []
    for i, u in enumerate(nodes):
        dist = bfs_all_distances(adj, u)  # u -> all

        # 只取上三角 (i<j)
        for v in nodes[i + 1:]:
            a = node_to_idx[u]
            b = node_to_idx[v]
            pair = f"{a}-{b}"  # a < b 一定成立（因为我们用 i<j）

            rows.append({
                "pair": pair,
                "job-ins": dist[v],
                "job-swp": pd.NA,
                "job-rev": pd.NA,
                "ope-ins": pd.NA,
                "ope-swp": pd.NA,
                "ope-rev": pd.NA
            })

    df = pd.DataFrame(rows, columns=[
        "pair",
        "job-ins", "job-swp", "job-rev",
        "ope-ins", "ope-swp", "ope-rev"
    ])

    os.makedirs(os.path.dirname(out_csv_path), exist_ok=True)
    df.to_csv(out_csv_path, index=False, encoding="utf-8-sig")
    print(f"Pairwise distance CSV saved: {os.path.abspath(out_csv_path)}")



if __name__ == "__main__":
    # 防止你误跑到旧脚本：启动时打印当前文件路径
    print("Running script:", os.path.abspath(__file__))

    filename = DEFAULT_INSTANCE_FILE
    csv_path = DEFAULT_CSV_FILE

    result = analyze_jle_ins_aspl(filename)
    instance_name = os.path.splitext(os.path.basename(filename))[0]

    append_aspl_to_csv(csv_path, instance_name, result["aspl"], result["feasible_num"])
