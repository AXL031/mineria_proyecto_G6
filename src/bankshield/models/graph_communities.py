"""Comunidades en dos redes: transacciones PaySim y relaciones de reclamos CFPB.

1. **Red transaccional** (cuentas origen -> destino). En PaySim casi todos los
   orígenes aparecen una sola vez, por lo que la red es un bosque de estrellas
   alrededor de cuentas receptoras. Se informa esa estructura y las
   comunidades que detecta Louvain, sin presentarlas como grupos sociales.
2. **Red de categorías de reclamos** (producto, subproducto, problema y
   empresa). Dos nodos se conectan cuando aparecen en el mismo reclamo; el peso
   es el número de reclamos y se filtra por información mutua puntual (PMI).
   Louvain y propagación de etiquetas descubren comunidades de productos y
   problemas relacionados.
"""

from collections import Counter
from itertools import combinations
import math
import time

import networkx as nx
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

COMPLAINT_FIELDS = ("product", "sub_product", "issue", "company")


def _partition_stats(graph, communities):
    sizes = sorted((len(c) for c in communities), reverse=True)
    return {"communities": len(communities), "modularity": float(nx.community.modularity(graph, communities)),
            "largest": sizes[:10], "singletons": int(sum(1 for size in sizes if size == 1))}


# ---------------------------------------------------------------------------
# Red transaccional
# ---------------------------------------------------------------------------

def transaction_window(path, max_rows):
    parquet = pq.ParquetFile(path)
    batches, rows = [], 0
    for batch in parquet.iter_batches(batch_size=200_000, columns=["step", "nameOrig", "nameDest", "type", "amount", "isFraud"]):
        batches.append(batch)
        rows += len(batch)
        if rows >= max_rows:
            break
    return pa.Table.from_batches(batches).to_pandas().head(max_rows)


def transaction_communities(frame, seed=42, top=15):
    graph = nx.Graph()
    edges = frame.groupby(["nameOrig", "nameDest"]).agg(weight=("amount", "size"), amount=("amount", "sum"),
                                                        fraud=("isFraud", "sum")).reset_index()
    graph.add_weighted_edges_from(edges[["nameOrig", "nameDest", "weight"]].itertuples(index=False))
    origins, destinations = set(frame.nameOrig), set(frame.nameDest)
    started = time.perf_counter()
    louvain = nx.community.louvain_communities(graph, weight="weight", seed=seed)
    louvain_seconds = time.perf_counter() - started
    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    fraud_by_dest = frame.groupby("nameDest").agg(received=("amount", "size"), fraud=("isFraud", "sum"),
                                                  amount=("amount", "sum"))
    hubs = []
    for community in sorted(louvain, key=len, reverse=True)[:top]:
        members = fraud_by_dest.loc[fraud_by_dest.index.intersection(list(community))]
        hub = members.received.idxmax() if len(members) else None
        rows = frame[frame.nameDest.isin(community)]
        hubs.append({"size": len(community), "hub": hub, "hub_in_degree": int(members.received.max()) if len(members) else 0,
                     "transactions": int(len(rows)), "amount": float(rows.amount.sum()),
                     "fraud_transactions": int(rows.isFraud.sum()),
                     "types": rows.type.value_counts().to_dict()})
    degrees = np.array([degree for _, degree in graph.degree()])
    return {
        "rows": int(len(frame)), "steps": [int(frame.step.min()), int(frame.step.max())],
        "nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
        "origins_also_destinations": int(len(origins & destinations)),
        "components": len(components), "largest_components": [len(c) for c in components[:10]],
        "degree": {"mean": float(degrees.mean()), "max": int(degrees.max()), "p99": float(np.quantile(degrees, 0.99))},
        "louvain": {**_partition_stats(graph, louvain), "seconds": louvain_seconds},
        "top_communities": hubs,
        "interpretation": ("La red es casi un bosque de estrellas: los orígenes rara vez se repiten, por lo que "
                           "Louvain recupera componentes centrados en cuentas receptoras. La modularidad alta "
                           "refleja esa fragmentación, no comunidades sociales."),
    }


# ---------------------------------------------------------------------------
# Red de categorías de reclamos
# ---------------------------------------------------------------------------

def complaint_graph(frame, min_count=50, min_pmi=0.0, top_companies=40):
    frame = frame.copy()
    keep = set(frame.company.value_counts().head(top_companies).index)
    frame.loc[~frame.company.isin(keep), "company"] = None
    nodes = Counter()
    pairs = Counter()
    for row in frame[list(COMPLAINT_FIELDS)].itertuples(index=False):
        items = sorted({f"{field}:{value}" for field, value in zip(COMPLAINT_FIELDS, row)
                        if isinstance(value, str) and value and value.lower() not in ("nan", "none")})
        nodes.update(items)
        pairs.update(combinations(items, 2))
    total = len(frame)
    graph = nx.Graph()
    for (left, right), count in pairs.items():
        if count < min_count:
            continue
        pmi = math.log((count * total) / (nodes[left] * nodes[right]))
        if pmi < min_pmi:
            continue
        graph.add_edge(left, right, weight=count, pmi=pmi)
    for node in graph.nodes:
        graph.nodes[node]["count"] = nodes[node]
        graph.nodes[node]["kind"] = node.split(":", 1)[0]
    return graph


def complaint_communities(frame, seed=42, min_count=50):
    graph = complaint_graph(frame, min_count=min_count)
    started = time.perf_counter()
    louvain = nx.community.louvain_communities(graph, weight="weight", seed=seed)
    louvain_seconds = time.perf_counter() - started
    started = time.perf_counter()
    label = list(nx.community.asyn_lpa_communities(graph, weight="weight", seed=seed))
    label_seconds = time.perf_counter() - started
    centrality = nx.pagerank(graph, weight="weight")
    communities = []
    for index, community in enumerate(sorted(louvain, key=lambda c: -sum(graph.nodes[n]["count"] for n in c))):
        members = sorted(community, key=lambda n: -centrality[n])
        by_kind = {}
        for node in members:
            kind, value = node.split(":", 1)
            by_kind.setdefault(kind, []).append(value)
        communities.append({"id": index, "size": len(community), "complaints_weight": int(sum(graph.nodes[n]["count"] for n in community)),
                            "top_members": [node.split(":", 1)[1] for node in members[:8]],
                            "by_kind": {kind: values[:8] for kind, values in by_kind.items()}})
    edges = sorted(graph.edges(data=True), key=lambda e: -e[2]["weight"])
    product_pairs = [{"source": u.split(":", 1)[1], "target": v.split(":", 1)[1], "kinds": [u.split(":")[0], v.split(":")[0]],
                      "complaints": int(d["weight"]), "pmi": float(d["pmi"])}
                     for u, v, d in edges if "product" in (u.split(":")[0], v.split(":")[0])][:25]
    membership = {node: index for index, community in enumerate(louvain) for node in community}
    lpa_membership = {node: index for index, community in enumerate(label) for node in community}
    nodes_sorted = sorted(graph.nodes)
    from sklearn.metrics import adjusted_rand_score
    agreement = adjusted_rand_score([membership[n] for n in nodes_sorted], [lpa_membership[n] for n in nodes_sorted])
    vis_nodes = sorted(graph.nodes, key=lambda n: -centrality[n])[:60]
    sub = graph.subgraph(vis_nodes)
    return {
        "complaints": int(len(frame)), "nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
        "edge_rule": f"co-ocurrencia en >= {min_count} reclamos y PMI >= 0",
        "louvain": {**_partition_stats(graph, louvain), "seconds": louvain_seconds},
        "label_propagation": {**_partition_stats(graph, label), "seconds": label_seconds},
        "agreement_ari": float(agreement),
        "communities": communities[:12],
        "strongest_relations": product_pairs,
        "central_nodes": [{"node": n.split(":", 1)[1], "kind": n.split(":")[0], "pagerank": float(centrality[n]),
                           "community": membership[n]} for n in vis_nodes[:20]],
        "visual": {"nodes": [{"id": n, "label": n.split(":", 1)[1][:40], "kind": graph.nodes[n]["kind"],
                              "community": membership[n], "count": int(graph.nodes[n]["count"])} for n in sub.nodes],
                   "edges": [{"source": u, "target": v, "weight": int(d["weight"])} for u, v, d in sub.edges(data=True)]},
    }


def load_complaints(path, columns=COMPLAINT_FIELDS):
    return pd.read_parquet(path, columns=list(columns))
