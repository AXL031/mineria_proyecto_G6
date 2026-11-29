"""Apriori, FP-Growth y ECLAT sobre las mismas cestas transaccionales.

Cada operación de D1 se convierte en una cesta de ítems discretos (tipo, tramos
de monto y saldo, banderas de saldo y la etiqueta ``isFraud``). Las cestas
idénticas se agregan con un peso, de modo que los tres algoritmos recorren el
mismo multiconjunto de transacciones sin muestrear el train completo.

Los tres algoritmos deben producir exactamente los mismos conjuntos frecuentes;
la comparación mide su costo (tiempo, candidatos/nodos) y verifica esa igualdad.
Las reglas se derivan una sola vez desde los conjuntos frecuentes con soporte,
confianza y lift.
"""

from collections import Counter, defaultdict
from itertools import combinations
import time

import numpy as np

from bankshield.features.association_transactions import item_masks

ALGORITHMS = ("apriori", "fp_growth", "eclat")


# ---------------------------------------------------------------------------
# Cestas ponderadas
# ---------------------------------------------------------------------------

def frame_baskets(frame, include_label=True):
    """Devuelve un ``Counter`` de cestas (tuplas ordenadas de ítems) -> filas."""
    masks = item_masks(frame)
    names = sorted(masks)
    matrix = np.column_stack([masks[name] for name in names]) if names else np.zeros((len(frame), 0), bool)
    if include_label:
        label = frame.isFraud.to_numpy(dtype=bool)
        matrix = np.column_stack([matrix, label, ~label])
        names = names + ["isFraud=true", "isFraud=false"]
    keys, counts = np.unique(matrix, axis=0, return_counts=True)
    baskets = Counter()
    for row, count in zip(keys, counts):
        baskets[tuple(name for name, flag in zip(names, row) if flag)] += int(count)
    return baskets


def dataset_baskets(dataset, partition, include_label=True):
    baskets = Counter()
    for frame in dataset.batches(partition):
        baskets.update(frame_baskets(frame, include_label))
    return baskets


def _attribute(item):
    return item.split("=", 1)[0]


def _valid(itemset):
    """Un conjunto no puede contener dos valores del mismo atributo."""
    return len({_attribute(item) for item in itemset}) == len(itemset)


# ---------------------------------------------------------------------------
# Apriori: generación por niveles y conteo sobre las cestas
# ---------------------------------------------------------------------------

def apriori(baskets, min_count, max_len):
    stats = {"candidates": 0, "passes": 0}
    counts = Counter()
    for basket, weight in baskets.items():
        for item in basket:
            counts[(item,)] += weight
    stats["candidates"] += len(counts)
    stats["passes"] += 1
    frequent = {itemset: count for itemset, count in counts.items() if count >= min_count}
    result = dict(frequent)
    size = 1
    while frequent and size < max_len:
        size += 1
        previous = sorted(frequent)
        candidates = set()
        for i, left in enumerate(previous):
            for right in previous[i + 1:]:
                if left[:-1] != right[:-1]:
                    continue
                candidate = tuple(sorted(set(left) | set(right)))
                if len(candidate) == size and _valid(candidate) and all(
                        sub in frequent for sub in combinations(candidate, size - 1)):
                    candidates.add(candidate)
        stats["candidates"] += len(candidates)
        if not candidates:
            break
        stats["passes"] += 1
        counts = Counter()
        for basket, weight in baskets.items():
            present = set(basket)
            for candidate in candidates:
                if present.issuperset(candidate):
                    counts[candidate] += weight
        frequent = {itemset: count for itemset, count in counts.items() if count >= min_count}
        result.update(frequent)
    return result, stats


# ---------------------------------------------------------------------------
# FP-Growth: árbol de prefijos y minería recursiva de bases condicionales
# ---------------------------------------------------------------------------

class _Node:
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item, self.count, self.parent, self.children, self.link = item, 0, parent, {}, None


def _build_tree(weighted_paths, min_count):
    support = Counter()
    for path, weight in weighted_paths:
        for item in path:
            support[item] += weight
    order = {item: (-count, item) for item, count in support.items() if count >= min_count}
    root, headers, nodes = _Node(None, None), {}, 0
    for path, weight in weighted_paths:
        node = root
        for item in sorted((item for item in path if item in order), key=order.get):
            child = node.children.get(item)
            if child is None:
                child = node.children[item] = _Node(item, node)
                child.link, headers[item] = headers.get(item), child
                nodes += 1
            child.count += weight
            node = child
    return headers, {item: support[item] for item in order}, nodes


def fp_growth(baskets, min_count, max_len):
    stats = {"tree_nodes": 0, "conditional_trees": 0}
    result = {}

    def grow(paths, suffix):
        headers, support, nodes = _build_tree(paths, min_count)
        stats["tree_nodes"] += nodes
        stats["conditional_trees"] += 1
        for item in sorted(support, key=lambda value: (support[value], value)):
            itemset = tuple(sorted((item, *suffix)))
            if not _valid(itemset):
                continue
            result[itemset] = support[item]
            if len(itemset) >= max_len:
                continue
            conditional = []
            node = headers[item]
            while node is not None:
                path, parent = [], node.parent
                while parent is not None and parent.item is not None:
                    path.append(parent.item)
                    parent = parent.parent
                if path:
                    conditional.append((path, node.count))
                node = node.link
            if conditional:
                grow(conditional, itemset)

    grow(list(baskets.items()), ())
    return result, stats


# ---------------------------------------------------------------------------
# ECLAT: formato vertical (tid-sets) e intersecciones en profundidad
# ---------------------------------------------------------------------------

def eclat(baskets, min_count, max_len):
    stats = {"intersections": 0}
    pairs = list(baskets.items())
    ids = [basket for basket, _ in pairs]
    weights = np.array([weight for _, weight in pairs], dtype=np.int64)
    vertical = defaultdict(list)
    for index, basket in enumerate(ids):
        for item in basket:
            vertical[item].append(index)
    tidsets = {item: np.array(rows, dtype=np.int64) for item, rows in vertical.items()}
    result = {}

    def extend(prefix, prefix_tids, items):
        for position, (item, tids) in enumerate(items):
            count = int(weights[tids].sum())
            if count < min_count:
                continue
            itemset = tuple(sorted((*prefix, item)))
            result[itemset] = count
            if len(itemset) >= max_len:
                continue
            suffix = []
            for other, other_tids in items[position + 1:]:
                if _attribute(other) in {_attribute(value) for value in itemset}:
                    continue
                stats["intersections"] += 1
                joined = np.intersect1d(tids, other_tids, assume_unique=True)
                if len(joined):
                    suffix.append((other, joined))
            if suffix:
                extend(itemset, tids, suffix)

    extend((), None, sorted(tidsets.items()))
    return result, stats


MINERS = {"apriori": apriori, "fp_growth": fp_growth, "eclat": eclat}


# ---------------------------------------------------------------------------
# Reglas y comparación
# ---------------------------------------------------------------------------

def derive_rules(itemsets, total, min_confidence, min_lift):
    """Reglas X -> y (consecuente de un ítem) desde los conjuntos frecuentes."""
    rules = []
    for itemset, count in itemsets.items():
        if len(itemset) < 2:
            continue
        for consequent in itemset:
            antecedent = tuple(item for item in itemset if item != consequent)
            antecedent_count = itemsets.get(antecedent)
            consequent_count = itemsets.get((consequent,))
            if not antecedent_count or not consequent_count:
                continue
            confidence = count / antecedent_count
            lift = confidence / (consequent_count / total)
            if confidence >= min_confidence and lift >= min_lift:
                rules.append({"antecedent": list(antecedent), "consequent": consequent,
                              "support": count / total, "antecedent_support": antecedent_count / total,
                              "confidence": confidence, "lift": lift, "joint_count": count})
    rules.sort(key=lambda rule: (-rule["lift"], -rule["support"], rule["antecedent"], rule["consequent"]))
    return rules


def evaluate_rule(rule, baskets):
    """Recalcula soporte, confianza y lift de una regla en otra partición."""
    total = sum(baskets.values())
    antecedent = set(rule["antecedent"])
    matches = joint = consequent = 0
    for basket, weight in baskets.items():
        present = set(basket)
        has_consequent = rule["consequent"] in present
        consequent += weight if has_consequent else 0
        if present.issuperset(antecedent):
            matches += weight
            joint += weight if has_consequent else 0
    confidence = joint / matches if matches else None
    prevalence = consequent / total if total else None
    return {"n": total, "antecedent_count": matches, "joint_count": joint,
            "support": joint / total if total else None, "confidence": confidence,
            "lift": confidence / prevalence if confidence is not None and prevalence else None}


class RowBaskets:
    """Cestas sin agregar: cada fila cuenta con peso 1 (misma interfaz que ``Counter``)."""

    def __init__(self, rows):
        self.rows = list(rows)

    def items(self):
        return ((row, 1) for row in self.rows)

    def values(self):
        return (1 for _ in self.rows)

    def __len__(self):
        return len(self.rows)


def expand_sample(baskets, size, seed=42):
    """Muestra filas individuales para medir el costo de cada algoritmo sin agregación."""
    rng = np.random.default_rng(seed)
    keys = list(baskets)
    weights = np.array([baskets[key] for key in keys], dtype=float)
    draws = rng.choice(len(keys), size=size, replace=True, p=weights / weights.sum())
    return RowBaskets(keys[index] for index in draws)


def compare_algorithms(train_baskets, min_support, max_len, min_confidence, min_lift, repeats=1):
    total = sum(train_baskets.values())
    min_count = max(1, int(np.ceil(min_support * total)))
    runs, outputs = {}, {}
    for name in ALGORITHMS:
        best = None
        for _ in range(repeats):
            started = time.perf_counter()
            itemsets, stats = MINERS[name](train_baskets, min_count, max_len)
            elapsed = time.perf_counter() - started
            best = elapsed if best is None else min(best, elapsed)
        outputs[name] = itemsets
        runs[name] = {"seconds": best, "itemsets": len(itemsets), "by_size": dict(sorted(Counter(
            len(itemset) for itemset in itemsets).items())), "work": stats}
    reference = outputs["apriori"]
    agreement = {name: {"same_itemsets": set(outputs[name]) == set(reference),
                        "same_counts": outputs[name] == reference} for name in ALGORITHMS}
    rules = derive_rules(reference, total, min_confidence, min_lift)
    for name in ALGORITHMS:
        runs[name]["rules"] = len(derive_rules(outputs[name], total, min_confidence, min_lift))
    return {"transactions": total, "distinct_baskets": len(train_baskets), "min_count": min_count,
            "runs": runs, "agreement": agreement, "rules": rules}
