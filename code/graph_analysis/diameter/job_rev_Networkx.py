# [EJOR curation 2026-12] output file name edit (.json); see README.md
import itertools
import json
import networkx as nx

def reverse_interval(s: str, i: int, j: int) -> str:
    """反转闭区间 [i, j]"""
    if i >= j:
        return s
    return s[:i] + s[i:j+1][::-1] + s[j+1:]

# ========== 1) 构造 jobrev feasible 解集合（"111222" 的所有不同排列） ==========
base = "1111122222"
solutions = sorted(set(''.join(p) for p in itertools.permutations(base)))
feasible_set = set(solutions)

# ========== 2) 构造 feasible 子图（基于区间 reverse 操作） ==========
G_feasible = nx.Graph()

# 添加节点
for idx, label in enumerate(solutions, start=1):
    G_feasible.add_node(idx, label=label, feasible=True)

# label -> node_id
feasible_ids = {G_feasible.nodes[n]["label"]: n for n in G_feasible.nodes()}

# 添加边：任意区间 reverse 后仍在 feasible_set
for current in solutions:
    u = feasible_ids[current]
    n = len(current)
    for i in range(n):
        for j in range(i + 1, n):  # i < j 才是有效区间
            neighbor = reverse_interval(current, i, j)
            if neighbor in feasible_set:
                v = feasible_ids[neighbor]
                if u != v:
                    G_feasible.add_edge(u, v)

# ========== 3) Diameter ==========
is_connected = nx.is_connected(G_feasible)

if is_connected:
    diameter = nx.diameter(G_feasible)
    component_diameters = None
    max_component_diameter = None
else:
    diameter = None
    component_diameters = []
    for comp in nx.connected_components(G_feasible):
        subg = G_feasible.subgraph(comp)
        component_diameters.append(nx.diameter(subg))
    max_component_diameter = max(component_diameters) if component_diameters else None

# ========== 4) 每个 feasible node 的 degree ==========
label_map = nx.get_node_attributes(G_feasible, "label")
degree_by_label = {label_map[n]: int(G_feasible.degree[n]) for n in G_feasible.nodes()}

# ========== 5) 输出（结构与参考程序一致，只是文件名换成 jobrev） ==========
output = {
    "FeasibleGraph": {
        "NumNodes": G_feasible.number_of_nodes(),
        "NumEdges": G_feasible.number_of_edges(),
        "IsConnected": is_connected,
        "Diameter": diameter,
        "ComponentDiameters": component_diameters,
        "MaxComponentDiameter": max_component_diameter
    },
    "FeasibleNodeDegree": degree_by_label
}

out_file = "jobrevfeasible_metrics_2j5m.json"
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Done. Output saved to {out_file}")