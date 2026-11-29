"""Minería de textos de reclamos: tópicos, términos relacionados y rasgos de opinión.

Pipeline (sección 13 de la propuesta): narrativa -> eliminación de ruido
(``narrative_clean`` ya quita los ``XXXX`` de censura) -> normalización ->
tokenización -> stopwords -> representación vectorial (TF-IDF / conteos) ->
NLP (NMF y LDA) -> extracción de información (tópicos, aspectos y términos
relacionados).
"""

import re
import time

import numpy as np
import pandas as pd
from sklearn.decomposition import NMF, LatentDirichletAllocation
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer
from sklearn.preprocessing import normalize

DOMAIN_STOPWORDS = {"xxxx", "xx", "told", "said", "called", "received", "did", "does", "just", "would", "could",
                    "also", "get", "got", "one", "time", "day", "days", "back", "since", "still", "even", "us",
                    "make", "made", "know", "want", "going", "asked", "never", "however", "please"}
STOPWORDS = sorted(ENGLISH_STOP_WORDS | DOMAIN_STOPWORDS)

# Aspectos del dominio financiero, análogos a producto/entrega/atención/servicio del ejemplo de la propuesta.
ASPECTS = {
    "Atención al cliente": ("customer service", "representative", "agent", "rude", "hold", "supervisor"),
    "Cobros y comisiones": ("fee", "fees", "charge", "charged", "interest", "overdraft"),
    "Reporte de crédito": ("credit report", "credit bureau", "equifax", "experian", "transunion", "inquiry"),
    "Cobranza de deudas": ("debt", "collection", "collector", "collect"),
    "Pagos y transferencias": ("payment", "payments", "transfer", "deposit", "wire"),
    "Fraude y robo de identidad": ("fraud", "fraudulent", "identity theft", "unauthorized", "scam"),
    "Hipoteca y préstamos": ("mortgage", "loan", "modification", "foreclosure", "escrow"),
    "Tarjetas": ("card", "credit card", "debit card"),
}
NEGATIVE_TERMS = ("unfair", "illegal", "harass", "harassment", "threat", "refuse", "refused", "error", "wrong",
                  "lied", "mistake", "frustrat", "unacceptable", "deceptive", "dispute", "complain")
SEED_TERMS = ("credit", "payment", "account", "fraud", "loan", "card", "debt", "mortgage")


def normalize_text(text):
    text = str(text).lower()
    text = re.sub(r"<(fecha|monto|censurado)>", " ", text)  # marcadores de anonimización de Silver
    text = re.sub(r"x{2,}", " ", text)
    text = re.sub(r"[^a-z\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_narratives(path, sample_size=30_000, seed=42):
    frame = pd.read_parquet(path, columns=["complaint_id", "date_received", "product", "issue", "narrative_clean",
                                           "redaction_count", "clean_word_count", "has_narrative",
                                           "narrative_is_repeated", "company_response_to_consumer", "timely_response"])
    frame = frame[frame.has_narrative & ~frame.narrative_is_repeated.fillna(False)]
    total = len(frame)
    frame = frame.sample(n=min(sample_size, total), random_state=seed).reset_index(drop=True)
    frame["text"] = frame.narrative_clean.map(normalize_text)
    return frame[frame.text.str.len() > 0].reset_index(drop=True), total


def _top_terms(components, vocabulary, n=12):
    return [[vocabulary[i] for i in np.argsort(row)[::-1][:n]] for row in components]


def umass_coherence(topics, binary, vocabulary_index, eps=1.0):
    """Coherencia UMass media (más alta = más coherente) sobre presencia binaria de términos."""
    doc_freq = np.asarray(binary.sum(axis=0)).ravel()
    scores = []
    for words in topics:
        ids = [vocabulary_index[w] for w in words if w in vocabulary_index][:10]
        pair_scores = []
        for i in range(1, len(ids)):
            for j in range(i):
                co = binary[:, ids[i]].multiply(binary[:, ids[j]]).sum()
                pair_scores.append(np.log((co + eps) / max(doc_freq[ids[j]], 1)))
        scores.append(float(np.mean(pair_scores)) if pair_scores else None)
    valid = [s for s in scores if s is not None]
    return float(np.mean(valid)) if valid else None, scores


def topic_diversity(topics):
    words = [w for topic in topics for w in topic[:10]]
    return len(set(words)) / len(words) if words else None


def fit_topics(frame, n_topics=10, seed=42, max_features=5000):
    tfidf = TfidfVectorizer(stop_words=STOPWORDS, max_features=max_features, min_df=10, max_df=0.5,
                            ngram_range=(1, 2), token_pattern=r"(?u)\b[a-z][a-z]+\b")
    counts = CountVectorizer(stop_words=STOPWORDS, max_features=max_features, min_df=10, max_df=0.5,
                             ngram_range=(1, 2), token_pattern=r"(?u)\b[a-z][a-z]+\b")
    X_tfidf = tfidf.fit_transform(frame.text)
    X_counts = counts.fit_transform(frame.text)
    results = {}
    started = time.perf_counter()
    nmf = NMF(n_components=n_topics, random_state=seed, init="nndsvda", max_iter=400)
    doc_topic_nmf = nmf.fit_transform(X_tfidf)
    nmf_seconds = time.perf_counter() - started
    started = time.perf_counter()
    lda = LatentDirichletAllocation(n_components=n_topics, random_state=seed, learning_method="online",
                                    batch_size=2048, max_iter=10)
    doc_topic_lda = lda.fit_transform(X_counts)
    lda_seconds = time.perf_counter() - started
    binary = (X_counts > 0).astype(np.int8).tocsc()
    index = counts.vocabulary_
    for name, model, vocab, doc_topic, seconds in (
            ("nmf", nmf, tfidf.get_feature_names_out(), doc_topic_nmf, nmf_seconds),
            ("lda", lda, counts.get_feature_names_out(), doc_topic_lda, lda_seconds)):
        topics = _top_terms(model.components_, vocab)
        coherence, per_topic = umass_coherence(topics, binary, index)
        dominant = doc_topic.argmax(axis=1)
        share = np.bincount(dominant, minlength=n_topics) / len(dominant)
        by_product = (pd.crosstab(frame["product"], dominant, normalize="index").round(4))
        results[name] = {
            "seconds": seconds, "coherence_umass": coherence, "diversity": topic_diversity(topics),
            "topics": [{"id": i, "terms": terms, "share": float(share[i]), "coherence": per_topic[i],
                        "label": " / ".join(terms[:3]),
                        "top_products": frame.loc[dominant == i, "product"].value_counts(normalize=True).head(3).round(4).to_dict()}
                       for i, terms in enumerate(topics)],
            "product_topic_share": {str(p): {str(k): float(v) for k, v in row.items()} for p, row in by_product.iterrows()},
        }
        if name == "lda":
            results[name]["perplexity"] = float(lda.perplexity(X_counts))
        if name == "nmf":
            results[name]["reconstruction_error"] = float(nmf.reconstruction_err_)
    return results, tfidf, X_tfidf


def related_terms(tfidf, X_tfidf, seeds=SEED_TERMS, n=8):
    """Términos más similares (coseno entre columnas TF-IDF) a cada término semilla."""
    vocab = tfidf.get_feature_names_out()
    index = {term: i for i, term in enumerate(vocab)}
    columns = normalize(X_tfidf.T.tocsr())
    related = {}
    for seed in seeds:
        if seed not in index:
            continue
        similarity = (columns @ columns[index[seed]].T).toarray().ravel()
        similarity[index[seed]] = -1
        best = np.argsort(similarity)[::-1][:n]
        related[seed] = [{"term": vocab[i], "cosine": float(similarity[i])} for i in best]
    return related


def opinion_features(frame):
    text = frame.text
    words = text.str.split().str.len()
    aspects = {}
    for aspect, keys in ASPECTS.items():
        mask = text.apply(lambda t, keys=keys: any(k in t for k in keys))
        aspects[aspect] = {"share": float(mask.mean()),
                           "timely_response_rate": float(frame.loc[mask, "timely_response"].mean()) if mask.any() else None}
    negative = text.apply(lambda t: sum(t.count(term) for term in NEGATIVE_TERMS))
    per_100 = negative / words.clip(lower=1) * 100
    by_product = frame.assign(words=words, negative_per_100=per_100).groupby("product").agg(
        complaints=("text", "size"), median_words=("words", "median"),
        negative_per_100=("negative_per_100", "mean"), redactions=("redaction_count", "mean")).sort_values(
        "complaints", ascending=False).head(12)
    return {"words": {"median": float(words.median()), "p90": float(words.quantile(0.9)), "mean": float(words.mean())},
            "redactions_mean": float(frame.redaction_count.mean()),
            "negative_terms_per_100_words": float(per_100.mean()),
            "aspects": dict(sorted(aspects.items(), key=lambda kv: -kv[1]["share"])),
            "by_product": by_product.reset_index().to_dict(orient="records"),
            "responses": frame.company_response_to_consumer.value_counts(normalize=True).head(6).round(4).to_dict()}
