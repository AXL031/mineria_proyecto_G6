"""Compara Apriori, FP-Growth y ECLAT sobre D1 (train) y evalúa reglas en test.

Uso:
    python scripts/compare_association_algorithms.py --config configs/associations.json
"""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.analytics_contract import AnalyticalDataset, resolve, strict_json
from bankshield.insights import write_insight
from bankshield.models.association_algorithms import compare_algorithms, dataset_baskets, evaluate_rule, expand_sample

DEFAULTS = {"comparison_min_support": 0.0002, "comparison_row_sample": 100000, "comparison_max_len": 4,
            "comparison_min_confidence": 0.3, "comparison_min_lift": 1.1, "comparison_top_rules": 40}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/associations.json")
    args = parser.parse_args()
    try:
        config = {**DEFAULTS, **strict_json(resolve(args.config))}
        dataset = AnalyticalDataset(*(resolve(config[key]) for key in (
            "input", "dataset_report", "discretization_report")), chunksize=config["chunksize"])
        train = dataset_baskets(dataset, "train")
        result = compare_algorithms(train, config["comparison_min_support"], config["comparison_max_len"],
                                    config["comparison_min_confidence"], config["comparison_min_lift"], repeats=3)
        sample = expand_sample(train, config["comparison_row_sample"])
        unaggregated = compare_algorithms(sample, config["comparison_min_support"], config["comparison_max_len"],
                                          config["comparison_min_confidence"], config["comparison_min_lift"])
        unaggregated.pop("rules")
        test = dataset_baskets(dataset, "test")
        rules = result.pop("rules")
        top = rules[:config["comparison_top_rules"]]
        fraud_rules = [rule for rule in rules if rule["consequent"] == "isFraud=true"][:15]
        for rule in [*top, *fraud_rules]:
            rule["test"] = evaluate_rule(rule, test)
        payload = {"dataset": dataset.identity(), "partition_mined": "train", "partition_evaluated": "test",
                   "config": {key: config[key] for key in DEFAULTS}, **result, "total_rules": len(rules),
                   "unaggregated_sample": {key: unaggregated[key] for key in ("transactions", "min_count", "runs", "agreement")},
                   "top_rules": top, "fraud_rules": fraud_rules,
                   "conclusion": ("Los tres algoritmos encuentran exactamente los mismos conjuntos frecuentes "
                                  "y reglas; difieren solo en costo computacional."
                                  if all(value["same_counts"] for value in result["agreement"].values())
                                  else "Los algoritmos difieren: revisar la implementación."),
                   "limitations": ["Cestas construidas con ítems discretos de D1; PaySim es simulado.",
                                   "Las reglas son asociaciones, no causas; se minan en train y se miden en test.",
                                   "Los tiempos dependen del equipo y se toman como el mínimo de tres corridas.",
                                   "La corrida agregada pondera cestas idénticas; la muestra sin agregar mide el costo fila a fila."]}
        path = write_insight("associations_comparison", payload, sources=[
            ROOT / "src/bankshield/models/association_algorithms.py", Path(__file__)])
        print(f"Reglas: {len(rules)}; itemsets: {result['runs']['apriori']['itemsets']}; reporte: {path}")
        for name, run in unaggregated["runs"].items():
            print(f"  sin agregar {name:10s} {run['seconds']:.3f} s")
        for name, run in result["runs"].items():
            print(f"  {name:10s} {run['seconds']:.4f} s, {run['itemsets']} itemsets, acuerdo={result['agreement'][name]}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"No se pudo comparar algoritmos de asociación: {exc}\n")


if __name__ == "__main__":
    main()
