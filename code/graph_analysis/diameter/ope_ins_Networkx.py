import itertools
import json
import networkx as nx

def satisfies_constraints(perm):
    pos = {value: i for i, value in enumerate(perm)}

    return (
        pos[1] < pos[2]
        and pos[3] < pos[4]
        and pos[5] < pos[6]
        and pos[7] < pos[8]
        and pos[9] < pos[10]
    )



def insert(s, i, j):
    s = list(s)
    val = s[i]

    if i < j:
        for k in range(i, j):
            s[k] = s[k + 1]
    else:
        for k in range(i, j, -1):
            s[k] = s[k - 1]

    s[j] = val

    return tuple(s)


# ========== 1) 构造 feasible 解集合 ==========

# 例如 5 jobs × 2 machines:
# operations = 1,2,...,10
base = tuple(range(1, 11))

permutations = itertools.permutations(base)

solutions1 = [
    p for p in permutations
    if satisfies_constraints(p)
]

feasible_set = set(solutions1)


# ========== 2) 仅构造 feasible 子图 ==========
G_feasible = nx.Graph()

# 节点
for idx, label in enumerate(solutions1, start=1):
    G_feasible.add_node(
        idx,
        label=label,
        feasible=True
    )


# tuple -> node_id
feasible_ids = {
    G_feasible.nodes[n]["label"]: n
    for n in G_feasible.nodes()
}


# 边
for current in solutions1:
    u = feasible_ids[current]

    for i in range(len(current)):
        for j in range(len(current)):

            if i == j:
                continue

            neighbor = insert(current, i, j)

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

    max_component_diameter = (
        max(component_diameters)
        if component_diameters
        else None
    )


# ========== 4) 每个 feasible node 的 degree ==========
label_map = nx.get_node_attributes(G_feasible, "label")

# JSON 的 key 必须是字符串，所以这里转成字符串
degree_by_label = {
    "-".join(map(str, label_map[n])): int(G_feasible.degree[n])
    for n in G_feasible.nodes()
}


# ========== 5) 输出 ==========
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


out_file = "opeinsfeasible_metrics_5j2m.json"

with open(out_file, "w", encoding="utf-8") as f:
    json.dump(
        output,
        f,
        ensure_ascii=False,
        indent=2
    )


print(f"Done. Output saved to {out_file}")