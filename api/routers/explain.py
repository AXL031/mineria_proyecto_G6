"""Explicación local (SHAP y LIME) de una predicción de fraude o de crédito."""

import logging

from fastapi import APIRouter, Depends, HTTPException

from api.routers.credit import CreditRequest, get_scorer as get_credit_scorer
from api.routers.fraud import FraudRequest, get_scorer as get_fraud_scorer
from bankshield.services.explain import explain_credit, explain_fraud
from bankshield.services.credit import CreditScorer
from bankshield.services.fraud import FraudScorer

router = APIRouter(prefix="/explain", tags=["Explicabilidad"])
logger = logging.getLogger(__name__)


def _explain(function, scorer, record):
    try:
        result = function(scorer, record)
    except (OSError, KeyError) as exc:
        raise HTTPException(503, "Fondo de explicación ausente; ejecutar scripts/build_explainability.py.") from exc
    except ValueError as exc:
        logger.exception("No se pudo explicar la predicción")
        raise HTTPException(503, "No se pudo explicar la predicción con el artefacto vigente.") from exc
    return {**result, "model_id": scorer.model_id}


@router.post("/fraud")
def explain_fraud_prediction(transaction: FraudRequest, scorer: FraudScorer = Depends(get_fraud_scorer)):
    """Factores que suben o bajan el score de fraude de una operación (no causales)."""
    return {**_explain(explain_fraud, scorer, transaction.model_dump()), "simulation_data": True}


@router.post("/credit")
def explain_credit_prediction(application: CreditRequest, scorer: CreditScorer = Depends(get_credit_scorer)):
    """Factores que suben o bajan la probabilidad de impago de una solicitud (no causales)."""
    return _explain(explain_credit, scorer, application.model_dump())
