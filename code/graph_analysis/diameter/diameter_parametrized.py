import argparse
import itertools
import json

import networkx as nx


# ---------------- moves (identical to the original scripts) ----------------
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


def swap(s, i, j):
    if i == j:
        return tuple(s)
    s = list(s)
    s[i], s[j] = s[j], s[i]
    return tuple(s)


def reverse_interval(s, i, j):
    if i >= j:
        return tuple(s)
    s = list(s)
    s[i:j + 1] = reversed(s[i:j + 1])
    return tuple(s)


# ---------------- node sets ----------------
def job_nodes(n_jobs, n_machines):
    base = tuple(j for j in range(1, n_jobs + 1) for _ in range(n_machines))
    return sorted(set(itertools.permutations(base)))


def ope_nodes(n_jobs, n_machines):
    def satisfies_constraints(perm):
        pos = {value: i for i, value in enumerate(perm)}
        for k in range(n_jobs):
            ops = range(k * n_machines + 1, (k + 1) * n_machines + 1)
            ops = list(ops)
            for a, b in zip(ops, ops[1:]):
                if not pos[a] < pos[b]:
                    return False
        return True

    base = tuple(range(1, n_jobs * n_machines + 1))
    return [p for p in itertools.permutations(base) if satisfies_constraints(p)]


def label(encoding, node):
    if encoding == "job":
        return "".join(map(str, node))
    if len(node) <= 9:          # the original ope scripts used plain strings when n*m <= 9 ...
        return "".join(map(str, node))
    return "-".join(map(str, node))  # ... and "1-2-...-10" keys when n*m = 10


def build_graph(encoding, operator, n_jobs, n_machines):
    nodes = job_nodes(n_jobs, n_machines) if encoding == "job" else ope_nodes(n_jobs, n_machines)
    feasible_set = set(nodes)
    G = nx.Graph()
    for idx, lab in enumerate(nodes, start=1):
        G.add_node(idx, label=lab, feasible=True)
    ids = {G.nodes[n]["label"]: n for n in G.nodes()}
    L = n_jobs * n_machines
    for current in nodes:
        u = ids[current]
        if operator == "ins":
            pairs = ((i, j) for i in range(L) for j in range(L) if i != j)
            move = insert
        elif operator == "swp":
            pairs = ((i, j) for i in range(L) for j in range(i + 1, L))
            move = swap
        elif operator == "rev":
            pairs = ((i, j) for i in range(L) for j in range(i + 1, L))
            move = reverse_interval
        else:
            raise ValueError(operator)
        for i, j in pairs:
            nb = move(current, i, j)
            if nb in feasible_set:
                v = ids[nb]
                if u != v:
                    G.add_edge(u, v)
    return G


def metrics(G, encoding):
    is_connected = nx.is_connected(G)
    if is_connected:
        diameter = nx.diameter(G)
        component_diameters = None
        max_component_diameter = None
    else:
        diameter = None
        component_diameters = [nx.diameter(G.subgraph(c)) for c in nx.connected_components(G)]
        max_component_diameter = max(component_diameters) if component_diameters else None
    label_map = nx.get_node_attributes(G, "label")
    degree_by_label = {label(encoding, label_map[n]): int(G.degree[n]) for n in G.nodes()}
    return {
        "FeasibleGraph": {
            "NumNodes": G.number_of_nodes(),
            "NumEdges": G.number_of_edges(),
            "IsConnected": is_connected,
            "Diameter": diameter,
            "ComponentDiameters": component_diameters,
            "MaxComponentDiameter": max_component_diameter,
        },
        "FeasibleNodeDegree": degree_by_label,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--encoding", choices=["job", "ope"], required=True)
    ap.add_argument("--operator", choices=["ins", "swp", "rev"], required=True)
    ap.add_argument("--jobs", type=int, required=True)
    ap.add_argument("--machines", type=int, required=True)
    ap.add_argument("--out", default=None, help="output JSON (default: <enc><op>feasible_metrics_<n>j<m>m.json)")
    args = ap.parse_args()
    G = build_graph(args.encoding, args.operator, args.jobs, args.machines)
    out = metrics(G, args.encoding)
    path = args.out or f"{args.encoding}{args.operator}feasible_metrics_{args.jobs}j{args.machines}m.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out["FeasibleGraph"]))
    print(f"Done. Output saved to {path}")


if __name__ == "__main__":
    main()
