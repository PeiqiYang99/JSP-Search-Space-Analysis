import argparse
import ast
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "code", "graph_analysis", "diameter"))
import diameter_parametrized as dp  # noqa: E402

PAT = re.compile(r"^(job|ope)(ins|swp|rev)feasible_metrics_(\d)j(\d)m\.json$")


def norm_key(k):
    k = k.strip()
    if k.startswith("("):
        return tuple(ast.literal_eval(k))
    if "-" in k:
        return tuple(int(x) for x in k.split("-"))
    return tuple(int(c) for c in k)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-nodes", type=int, default=3000)
    ap.add_argument("--structure-only-for-large", action="store_true",
                    help="for files above --max-nodes, compare nodes/edges/degrees but not the diameter")
    args = ap.parse_args()
    failures = 0
    for path in sorted(glob.glob(os.path.join(REPO, "results", "diameter", "raw_json", "*.json"))):
        name = os.path.basename(path)
        m = PAT.match(name)
        if not m:
            print(f"SKIP (unrecognised name) {name}")
            continue
        enc, op, n, mm = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        with open(path, encoding="utf-8") as f:
            arch = json.load(f)
        large = arch["FeasibleGraph"]["NumNodes"] > args.max_nodes
        if large and not args.structure_only_for_large:
            print(f"SKIP (too large: {arch['FeasibleGraph']['NumNodes']} nodes) {name}")
            continue
        G = dp.build_graph(enc, op, n, mm)
        if large:  # structure only: nodes, edges, connectivity, degrees (no all-pairs diameter)
            import networkx as nx
            label_map = nx.get_node_attributes(G, "label")
            new = {"FeasibleGraph": {"NumNodes": G.number_of_nodes(), "NumEdges": G.number_of_edges(),
                                     "IsConnected": nx.is_connected(G), "Diameter": "(not recomputed)"},
                   "FeasibleNodeDegree": {dp.label(enc, label_map[v]): int(G.degree[v]) for v in G.nodes()}}
        else:
            new = dp.metrics(G, enc)
        a, b = arch["FeasibleGraph"], new["FeasibleGraph"]
        keys = ["NumNodes", "NumEdges", "IsConnected"] + ([] if large else ["Diameter"])
        ok = all(a[k] == b[k] for k in keys)
        da = {norm_key(k): v for k, v in arch["FeasibleNodeDegree"].items()}
        db = {norm_key(k): v for k, v in new["FeasibleNodeDegree"].items()}
        ok = ok and da == db
        failures += (not ok)
        print(f"{'OK  ' if ok else 'FAIL'} {name}: nodes={b['NumNodes']} edges={b['NumEdges']} diameter={b['Diameter']}")
    print("ALL CHECKED FILES MATCH" if failures == 0 else f"{failures} FILE(S) DIFFER")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
