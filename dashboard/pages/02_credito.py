"""Riesgo crediticio: solicitud, probabilidad calibrada y factores; solo consume la API."""

import os

import pandas as pd
import requests
import streamlit as st
from bankshield.ui import configure_page, page_guide, status_notice
from bankshield.ux import page_intro, page_pager, problem, verdict

API_URL = os.environ.get("BANKSHIELD_API_URL", "http://127.0.0.1:8000").rstrip("/")
configure_page(page_title="Crédito | BankShield", page_icon="💳", layout="wide")
page_intro("credito")
st.caption("Demostración académica sobre un dataset público de solicitudes de préstamo.")
st.info("La clase positiva es el impago (`loan_status` = 1 según el publicador del dataset). La probabilidad está calibrada con datos históricos, pero no define un monto ni un límite "
        "de crédito: ese cálculo requiere pérdida en caso de impago, plazo, margen y costo de fondeo.")

FACTOR_NAMES = {
    "person_age": "Edad", "person_income": "Ingreso anual", "person_emp_length": "Antigüedad laboral (años)",
    "loan_amnt": "Monto solicitado", "loan_percent_income": "Monto / ingreso",
    "cb_person_cred_hist_length": "Historial crediticio (años)",
    "person_home_ownership": "Vivienda", "loan_intent": "Finalidad",
    "cb_person_default_on_file": "Impago previo registrado",
}


def call_api(method, endpoint, **kwargs):
    try:
        response = requests.request(method, f"{API_URL}/api/credit/{endpoint}", timeout=20, **kwargs)
        if response.status_code == 503:
            st.error("El modelo no está disponible. Revisa su generación y las versiones del entorno del servidor.")
            problem("missing")
            return None
        if response.status_code == 422:
            st.error("Los datos no cumplen el contrato de la solicitud (rangos o coherencia edad/antigüedad).")
            problem("invalid")
            return None
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        st.error("No se pudo consultar la API. Comprueba que está iniciada e inténtalo de nuevo.")
        problem("offline")
        return None


def example_buttons(prefix, examples):
    """Botones que rellenan el formulario con un caso de ejemplo (evita errores de captura)."""
    st.markdown("**¿No sabes qué poner?** Carga un ejemplo y luego pulsa el botón azul.")
    for column, (label, values) in zip(st.columns(len(examples)), examples.items()):
        if column.button(label, key=f"{prefix}_ejemplo_{label}", width="stretch"):
            st.session_state.update(values)
            st.toast(f"Ejemplo cargado: {label}")


st.session_state.setdefault("cr_age", 30)
st.session_state.setdefault("cr_income", 55000.0)
st.session_state.setdefault("cr_unknown", False)
st.session_state.setdefault("cr_emp", 4.0)
st.session_state.setdefault("cr_history", 5)
st.session_state.setdefault("cr_home", "RENT")
st.session_state.setdefault("cr_intent", "PERSONAL")
st.session_state.setdefault("cr_amount", 10000.0)
st.session_state.setdefault("cr_default", "N")
example_buttons("credito", {
    "Perfil de bajo riesgo": {"cr_age": 38, "cr_income": 95000.0, "cr_emp": 10.0, "cr_history": 12, "cr_home": "MORTGAGE",
                              "cr_intent": "HOMEIMPROVEMENT", "cr_amount": 6000.0, "cr_default": "N", "cr_unknown": False},
    "Perfil de alto riesgo": {"cr_age": 23, "cr_income": 18000.0, "cr_emp": 1.0, "cr_history": 2, "cr_home": "RENT",
                              "cr_intent": "MEDICAL", "cr_amount": 12000.0, "cr_default": "Y", "cr_unknown": False},
})
with st.form("credit_application"):
    left, right = st.columns(2)
    age = left.number_input("Edad", min_value=18, max_value=100, step=1, key="cr_age")
    income = left.number_input("Ingreso anual", min_value=1.0, step=1000.0, key="cr_income",
                               help="Ingreso bruto del solicitante en un año.")
    unknown_emp = left.checkbox("Antigüedad laboral desconocida", key="cr_unknown",
                                help="Márcalo si no sabes cuántos años lleva trabajando; el modelo lo trata como dato faltante.")
    emp = left.number_input("Antigüedad laboral (años)", min_value=0.0, max_value=60.0, key="cr_emp",
                            help="Debe ser menor que la edad menos 14 años.")
    history = left.number_input("Historial crediticio (años)", min_value=0, max_value=60, step=1, key="cr_history",
                                help="Años desde el primer crédito registrado.")
    home = right.selectbox("Vivienda", ["RENT", "MORTGAGE", "OWN", "OTHER"], key="cr_home",
                           help="RENT: alquila · MORTGAGE: hipoteca · OWN: propia · OTHER: otra.")
    intent = right.selectbox("Finalidad", ["PERSONAL", "EDUCATION", "MEDICAL", "VENTURE",
                                           "HOMEIMPROVEMENT", "DEBTCONSOLIDATION"], key="cr_intent",
                             help="Para qué se pide el préstamo.")
    amount = right.number_input("Monto solicitado", min_value=1.0, step=500.0, key="cr_amount")
    default_file = right.selectbox("Impago previo registrado", ["N", "Y"], key="cr_default",
                                   help="Y si el solicitante dejó de pagar un crédito antes.")
    submitted = st.form_submit_button("Evaluar solicitud", type="primary")

if submitted:
    application = {
        "person_age": int(age), "person_income": float(income),
        "person_home_ownership": home, "person_emp_length": None if unknown_emp else float(emp),
        "loan_intent": intent, "loan_amnt": float(amount),
        "cb_person_default_on_file": default_file, "cb_person_cred_hist_length": int(history),
    }
    result = call_api("POST", "predict", json=application)
    st.session_state["credit_prediction"] = {"result": result, "input": application} if result is not None else None

prediction = st.session_state.get("credit_prediction")
if prediction:
    result = prediction["result"]
    columns = st.columns(3)
    columns[0].metric("Probabilidad de impago (asumido)", f"{result['default_probability']:.1%}")
    columns[1].metric("Umbral de alto riesgo", f"{result['threshold']:.1%}")
    columns[2].metric("Clasificación", "Alto riesgo" if result["high_risk"] else "Riesgo bajo")
    status_notice("danger" if result["high_risk"] else "success",
                  "Alto riesgo según el modelo" if result["high_risk"] else "Riesgo bajo según el umbral",
                  "Resultado académico del modelo; no aprueba ni rechaza una solicitud de crédito.")
    probability, threshold = result["default_probability"], result["threshold"]
    verdict("alto" if result["high_risk"] else ("medio" if probability >= threshold * 0.6 else "bajo"),
            "Riesgo alto de impago" if result["high_risk"] else "Riesgo bajo de impago",
            f"De cada 100 solicitudes parecidas, unas {probability * 100:.0f} no se pagarían según el modelo "
            f"(se marca alto riesgo desde {threshold * 100:.0f}).",
            value=probability, threshold=threshold, scale=("0 %", "100 %"),
            bullets=["Mira abajo los factores que más suben o bajan el riesgo de esta solicitud.",
                     "Es un resultado académico: no aprueba ni rechaza créditos."])
    st.caption(f"Modelo: {result['model_id']}")
    st.write("Se marca alto riesgo cuando la probabilidad es mayor o igual al umbral. "
             "El umbral procede de costes académicos supuestos (aprobar a un moroso cuesta 5× rechazar a un buen pagador).")
    with st.expander("Factores que más mueven la probabilidad", expanded=True):
        rows = [{"Variable": FACTOR_NAMES.get(f["feature"], f["feature"]), "Valor": str(f["value"]),
                 "Referencia (mediana/moda)": str(f["reference"]), "Efecto en probabilidad": f["effect"]}
                for f in result["factors"]]
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.caption("Efecto = probabilidad con el dato real − probabilidad al sustituirlo por la referencia del "
                   "entrenamiento. Es una descripción del modelo, no una relación causal; positivo sube el riesgo.")

st.subheader("Evaluación del modelo cargado")
if st.button("Consultar métricas y versión"):
    evaluation = call_api("GET", "model")
    if evaluation is not None:
        st.caption(f"Modelo: {evaluation['model_id']}")
        if prediction and evaluation["model_id"] != prediction["result"]["model_id"]:
            st.warning("El modelo cambió desde la predicción mostrada. Vuelve a evaluar para comparar.")
        test = evaluation.get("test") or {}
        rows = [{"Modelo": name, "ROC-AUC": r["roc_auc"], "AP": r["average_precision"], "Brier": r["brier"],
                 "ECE": r["ece"], "Precisión": r["precision"], "Recall": r["recall"]}
                for name, r in test.items()]
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True)
            st.caption("Partición aleatoria estratificada sin fecha ni cliente: puede sobreestimar el desempeño "
                       "sobre clientes futuros. Los modelos «sin calibrar» usan umbral 0.5 solo como referencia.")
        else:
            st.warning("El artefacto no incluye métricas de prueba.")
        st.json({key: evaluation.get(key) for key in
                 ("source", "training_input", "main_model", "partitions", "versions",
                  "threshold_selection", "limitations")})

page_pager("credito")
