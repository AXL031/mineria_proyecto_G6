"""Tópicos (NMF vs LDA), términos relacionados y rasgos de las narrativas de reclamos.

Uso:
    python scripts/build_text_topics.py --sample-size 30000 --topics 10
"""

import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.insights import write_insight
from bankshield.models.text_topics import (ASPECTS, NEGATIVE_TERMS, STOPWORDS, fit_topics, load_narratives,
                                           opinion_features, related_terms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/silver/complaints/complaints.parquet")
    parser.add_argument("--sample-size", type=int, default=30_000)
    parser.add_argument("--topics", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        frame, available = load_narratives(args.input, args.sample_size, args.seed)
        models, tfidf, X = fit_topics(frame, args.topics, args.seed)
        related = related_terms(tfidf, X)
        opinions = opinion_features(frame)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"No se pudo ejecutar la minería de textos: {exc}\n")
    best = max(("nmf", "lda"), key=lambda name: models[name]["coherence_umass"] or -1e9)
    payload = {
        "narratives_available": int(available), "sample_size": int(len(frame)), "n_topics": args.topics,
        "pipeline": ["Narrativa", "Eliminación de ruido (censura XXXX, signos)", "Normalización (minúsculas)",
                     "Tokenización (palabras >= 2 letras, bigramas)",
                     f"Stopwords ({len(STOPWORDS)} inglés + dominio)", "Representación TF-IDF / conteos",
                     "NMF y LDA", "Tópicos, aspectos y términos relacionados"],
        "models": models, "best_by_coherence": best, "related_terms": related, "opinions": opinions,
        "aspect_dictionary": {key: list(values) for key, values in ASPECTS.items()},
        "negative_terms": list(NEGATIVE_TERMS),
        "duration_seconds": time.perf_counter() - started,
        "limitations": [
            "Muestra aleatoria fija de narrativas no repetidas; CFPB censura datos personales con XXXX.",
            "Tópicos no supervisados: las etiquetas son los términos dominantes, no categorías oficiales.",
            "El conteo de términos negativos es un léxico simple, no un modelo de sentimiento validado."],
    }
    path = write_insight("text_topics", payload, sources=[ROOT / "src/bankshield/models/text_topics.py", Path(__file__)])
    print(f"Narrativas: {len(frame)}; mejor coherencia: {best}; {path}")
    for name in ("nmf", "lda"):
        print(f"  {name}: coherencia {models[name]['coherence_umass']:.3f}, diversidad {models[name]['diversity']:.2f}")
        for topic in models[name]["topics"][:3]:
            print("    ", topic["label"])


if __name__ == "__main__":
    main()
