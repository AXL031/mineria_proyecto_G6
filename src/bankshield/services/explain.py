"""Funciones de predicción sobre variables de entrada para explicar fraude y crédito."""

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from bankshield.explain import explain_instance
from bankshield.features.credit import INPUT_FIELDS, build_credit_feature_frame
from bankshield.features.fraud import RAW_FEATURES, build_fraud_feature_frame
from bankshield.insights import read_insight

FRAUD_INPUTS = list(RAW_FEATURES)
CREDIT_INPUTS = list(INPUT_FIELDS)


def fraud_predict(scorer):
    def predict(frame):
        with threadpool_limits(limits=1):
            return scorer.pipeline.predict_proba(build_fraud_feature_frame(frame[FRAUD_INPUTS].reset_index(drop=True)))[:, 1]
    return predict


def credit_predict(scorer):
    def predict(frame):
        records = frame[CREDIT_INPUTS].astype(object).where(frame[CREDIT_INPUTS].notna(), None).to_dict("records")
        return scorer._probability(build_credit_feature_frame(records, scorer.feature_set))
    return predict


def background(name):
    """Fondo de referencia guardado por ``scripts/build_explainability.py``."""
    report = read_insight("explainability")
    rows = report["backgrounds"][name]
    frame = pd.DataFrame(rows)
    if name == "credit":
        for column in ("person_age", "cb_person_cred_hist_length"):
            frame[column] = frame[column].astype(int)
        frame["person_emp_length"] = pd.to_numeric(frame["person_emp_length"], errors="coerce")
    return frame


def explain_fraud(scorer, record, background_frame=None):
    frame = pd.DataFrame([record])[FRAUD_INPUTS]
    base = background_frame if background_frame is not None else background("fraud")
    return explain_instance(fraud_predict(scorer), frame, base[FRAUD_INPUTS], threshold=scorer.threshold)


def explain_credit(scorer, record, background_frame=None):
    frame = pd.DataFrame([record])[CREDIT_INPUTS]
    frame["person_emp_length"] = pd.to_numeric(frame["person_emp_length"], errors="coerce")
    base = background_frame if background_frame is not None else background("credit")
    return explain_instance(credit_predict(scorer), frame, base[CREDIT_INPUTS], threshold=scorer.threshold)


def as_records(frame):
    clean = frame.replace({np.nan: None})
    return clean.to_dict("records")
