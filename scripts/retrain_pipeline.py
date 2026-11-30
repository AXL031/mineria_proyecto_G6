"""Pipeline de reentrenamiento guiado por el monitoreo de deriva.

Lee ``artifacts/reports/insights/drift.json``; si la regla recomienda
reentrenar (o se usa ``--force``) ejecuta, en orden, las etapas de
``scripts/prepare_demo.py`` de los modelos afectados y regenera monitoreo,
registro y explicabilidad. Por defecto solo muestra el plan (``--execute`` lo
ejecuta). Cada versión nueva queda identificada por el SHA-256 del modelo.

Uso:
    python scripts/retrain_pipeline.py            # plan
    python scripts/retrain_pipeline.py --execute  # reentrena si corresponde
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.insights import read_insight

STAGES = {"fraud": ["fraud-training", "fraud-patterns"], "regression": ["regression"], "associations": ["associations"]}
AFTER = [["scripts/monitor_drift.py"], ["scripts/build_explainability.py"]]


def plan(force=False):
    try:
        drift = read_insight("drift")
        decision = drift["paysim"]["decision"]
    except (OSError, ValueError, KeyError):
        decision = {"retrain_recommended": False, "reasons": ["Sin reporte de deriva: ejecutar monitor_drift.py."]}
    run = force or decision.get("retrain_recommended", False)
    commands = []
    if run:
        for stages in STAGES.values():
            commands.append(["scripts/prepare_demo.py", "--scope", "full", "--force", *sum((["--stage", s] for s in stages), [])])
        commands.extend(AFTER)
    return {"retrain": run, "forced": force, "reasons": decision.get("reasons", []), "commands": commands}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    steps = plan(args.force)
    print(json.dumps(steps, ensure_ascii=False, indent=2))
    if not args.execute or not steps["retrain"]:
        return
    for command in steps["commands"]:
        print("->", " ".join(command))
        result = subprocess.run([sys.executable, *command], cwd=ROOT)
        if result.returncode:
            parser.exit(result.returncode, f"Falló: {' '.join(command)}\n")


if __name__ == "__main__":
    main()
