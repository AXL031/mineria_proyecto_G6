"""Explicabilidad: por qué el modelo predice lo que predice (SHAP, LIME, permutación)."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, request_json
from bankshield.ui import configure_page
from bankshield.ux import page_intro, page_pager, problem, verdict

configure_page(page_title="Explicabilidad | BankShield", page_icon=":material/psychology:", layout="wide")
page_intro("explicabilidad")
st.caption("No solo qué predice el modelo, sino por qué. Las explicaciones describen el modelo; no son causas del fraude o del impago.")

report = insight("explainability")


def effects_frame(rows):
    frame = pd.DataFrame(rows)
    if "value" in frame:
        frame["value"] = frame["value"].astype("string")
    return frame


def effect_chart(rows, title):
    frame = effects_frame(rows)
    frame["Dirección"] = frame["effect"].map(lambda v: "Sube el riesgo" if v > 0 else "Baja el riesgo")
    return alt.Chart(frame).mark_bar().encode(
        x=alt.X("effect:Q", title=title), y=alt.Y("feature:N", sort=alt.EncodingSortField("effect", op="max", order="descending"), title=None),
        color=alt.Color("Dirección:N", scale=alt.Scale(domain=["Sube el riesgo", "Baja el riesgo"], range=["#EA4335", "#34A853"])),
        tooltip=["feature", "effect", "value"] if "value" in frame else ["feature", "effect"])


def show_explanation(result):
    top = result["shap"][:2]
    reasons = [f"{row['feature']} = {row.get('value')} {'sube' if row['effect'] > 0 else 'baja'} el resultado en {abs(row['effect']):.3f}"
               for row in top]
    high = result.get("label") == "Alto riesgo"
    verdict("alto" if high else "bajo", f"Resultado: {result.get('label', 'sin etiqueta')}",
            "Estas son las dos variables que más pesaron en esta predicción:", bullets=reasons)
    columns = st.columns(3)
    columns[0].metric("Predicción", f"{result['prediction']:.4f}")
    columns[1].metric("Valor base (fondo)", f"{result['base_value']:.4f}")
    columns[2].metric("Resultado", result.get("label", "—"))
    left, right = st.columns(2)
    left.markdown("**SHAP** (suma de efectos = predicción − base)")
    left.altair_chart(effect_chart(result["shap"], "Efecto SHAP"), width="stretch")
    right.markdown(f"**LIME** (R² local {result['lime_local_r2']:.2f})" if result.get("lime_local_r2") is not None else "**LIME**")
    right.altair_chart(effect_chart(result["lime"], "Peso LIME"), width="stretch")
    st.markdown("**Factores principales**")
    for row in result["shap"][:4]:
        arrow = "↑" if row["effect"] > 0 else "↓"
        st.markdown(f"- {row['feature']} = `{row.get('value')}` {arrow} ({row['effect']:+.4f})")


tab_fraud, tab_credit, tab_global = st.tabs(["Explicar una operación (fraude)", "Explicar una solicitud (crédito)", "Importancia global"])
with tab_fraud:
    with st.form("explain_fraud"):
        columns = st.columns(3)
        tx_type = columns[0].selectbox("Tipo", ["TRANSFER", "CASH_OUT", "PAYMENT", "DEBIT", "CASH_IN"])
        amount = columns[1].number_input("Monto", min_value=0.0, value=181000.0, step=1000.0)
        balance = columns[2].number_input("Saldo anterior del origen", min_value=0.0, value=181000.0, step=1000.0)
        submitted = st.form_submit_button("Explicar", type="primary")
    if submitted or "fraud_result" not in st.session_state:
        st.session_state["fraud_result"] = request_json(
            "POST", "/api/explain/fraud", quiet=not submitted, json={"type": tx_type, "amount": float(amount), "oldbalanceOrg": float(balance)})
    if not submitted and st.session_state.get("fraud_result"):
        st.caption("Resultado del último caso explicado (al abrir la página, un ejemplo con los valores por defecto).")
    if st.session_state.get("fraud_result"):
        show_explanation(st.session_state["fraud_result"])
with tab_credit:
    with st.form("explain_credit"):
        columns = st.columns(4)
        age = columns[0].number_input("Edad", 18, 100, 28)
        income = columns[1].number_input("Ingreso anual", min_value=1.0, value=42000.0, step=1000.0)
        emp = columns[2].number_input("Antigüedad laboral (años)", 0.0, 60.0, 3.0)
        amount = columns[3].number_input("Monto solicitado", min_value=1.0, value=12000.0, step=500.0)
        columns = st.columns(4)
        history = columns[0].number_input("Historial crediticio (años)", 0, 60, 4)
        home = columns[1].selectbox("Vivienda", ["RENT", "MORTGAGE", "OWN", "OTHER"])
        intent = columns[2].selectbox("Propósito", ["PERSONAL", "EDUCATION", "MEDICAL", "VENTURE", "HOMEIMPROVEMENT", "DEBTCONSOLIDATION"])
        default = columns[3].selectbox("Impago previo", ["N", "Y"])
        submitted = st.form_submit_button("Explicar", type="primary")
    if submitted or "credit_result" not in st.session_state:
        payload = {"person_age": int(age), "person_income": float(income), "person_home_ownership": home,
                   "person_emp_length": float(emp), "loan_intent": intent, "loan_amnt": float(amount),
                   "cb_person_default_on_file": default, "cb_person_cred_hist_length": int(history)}
        st.session_state["credit_result"] = request_json("POST", "/api/explain/credit", quiet=not submitted, json=payload)
    if not submitted and st.session_state.get("credit_result"):
        st.caption("Resultado del último caso explicado (al abrir la página, un ejemplo con los valores por defecto).")
    if st.session_state.get("credit_result"):
        show_explanation(st.session_state["credit_result"])
with tab_global:
    if report:
        generated_caption(report)
        for name, label in (("fraud", "Fraude (PaySim)"), ("credit", "Riesgo crediticio")):
            section = report.get(name, {})
            st.subheader(label)
            if "error" in section:
                st.warning(section["error"])
                continue
            left, right = st.columns(2)
            shap = pd.DataFrame(section["global_shap"]["mean_abs"])
            left.markdown(f"**Media |SHAP|** ({section['global_shap']['instances']} instancias)")
            left.altair_chart(alt.Chart(shap).mark_bar(color="#4285F4").encode(x="mean_abs_shap:Q", y=alt.Y("feature:N", sort="-x")),
                              width="stretch")
            permutation = pd.DataFrame(section["permutation_importance"]["importances"])
            right.markdown(f"**Importancia por permutación** (caída de {section['permutation_importance']['metric']})")
            right.altair_chart(alt.Chart(permutation).mark_bar(color="#34A853").encode(x="importance:Q", y=alt.Y("feature:N", sort="-x")),
                               width="stretch")
            for example in section["examples"]:
                with st.expander(f"Ejemplo: {example['case']} — predicción {example['prediction']:.4f} ({example.get('label', '')})"):
                    st.json(example["input"])
                    st.dataframe(effects_frame(example["shap"]).round(5), hide_index=True)
        with st.expander("Métodos y limitaciones"):
            for key, value in report["methods"].items():
                st.markdown(f"- **{key}:** {value}")
            for item in report["limitations"]:
                st.markdown(f"- {item}")

page_pager("explicabilidad")
