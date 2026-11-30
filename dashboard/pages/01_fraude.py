"""Demostración de fraude que consume exclusivamente la API."""

import os

import pandas as pd
import requests
import streamlit as st
from bankshield.ui import configure_page, page_guide, status_notice
from bankshield.ux import page_intro, page_pager, problem, verdict

API_URL = os.environ.get("BANKSHIELD_API_URL", "http://127.0.0.1:8000").rstrip("/")
configure_page(page_title="Fraude | BankShield", page_icon="🛡", layout="wide")
page_intro("fraude")
st.caption("Demostración sobre transacciones simuladas de PaySim.")
st.info("El score no es una probabilidad calibrada. La alerta usa el umbral elegido en validación; los montos no tienen una moneda verificada.")
st.caption("El saldo anterior debe estar disponible antes de ejecutar la operación. Si no se dispone de él, este modelo no aplica; no sustituirlo por el saldo posterior ni inventar un valor.")


def call_api(method, endpoint, **kwargs):
    try:
        response = requests.request(method, f"{API_URL}/api/fraud/{endpoint}", timeout=20, **kwargs)
        if response.status_code == 503:
            if endpoint == "associations":
                st.error("Las asociaciones descubiertas no están disponibles. Ejecuta la minería offline y revisa su reporte.")
                problem("missing")
            elif endpoint == "patterns":
                st.error("Los patrones no están disponibles. Genera el reporte para el modelo vigente y revisa que el modelo pueda cargarse.")
                problem("missing")
            else:
                st.error("El modelo no está disponible. Revisa su generación y las versiones del entorno del servidor.")
                problem("missing")
            return None
        if response.status_code == 422:
            st.error("Los datos enviados no cumplen el contrato de la transacción.")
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


st.session_state.setdefault("fraud_type", "TRANSFER")
st.session_state.setdefault("fraud_amount", 1000.0)
st.session_state.setdefault("fraud_balance", 500.0)
example_buttons("fraude", {
    "Pago cotidiano": {"fraud_type": "PAYMENT", "fraud_amount": 120.0, "fraud_balance": 5000.0},
    "Transferencia que vacía la cuenta": {"fraud_type": "TRANSFER", "fraud_amount": 181000.0, "fraud_balance": 181000.0},
    "Retiro grande con saldo": {"fraud_type": "CASH_OUT", "fraud_amount": 250000.0, "fraud_balance": 900000.0},
})
with st.form("fraud_transaction"):
    tx_type = st.selectbox("Tipo de operación", ["TRANSFER", "CASH_OUT", "PAYMENT", "DEBIT", "CASH_IN"], key="fraud_type",
                           help="TRANSFER: envío a otra cuenta · CASH_OUT: retiro · PAYMENT: pago a comercio · DEBIT: débito · CASH_IN: depósito.")
    amount = st.number_input("Monto solicitado", min_value=0.0, key="fraud_amount",
                             help="Cuánto dinero mueve la operación (unidades simuladas, sin moneda).")
    balance = st.number_input("Saldo anterior del origen", min_value=0.0, key="fraud_balance",
                              help="Saldo que tenía la cuenta ANTES de la operación. No uses el saldo posterior.")
    submitted = st.form_submit_button("Evaluar transacción", type="primary")

if submitted:
    transaction = {"type": tx_type, "amount": amount, "oldbalanceOrg": balance}
    result = call_api("POST", "predict", json=transaction)
    st.session_state["fraud_prediction"] = {"result": result, "input": transaction} if result is not None else None

prediction = st.session_state.get("fraud_prediction")
if prediction:
    result, transaction = prediction["result"], prediction["input"]
    columns = st.columns(3)
    columns[0].metric("Score", f"{result['score']:.6f}")
    columns[1].metric("Umbral", f"{result['threshold']:.6f}")
    columns[2].metric("Alerta", "Sí" if result["alert"] else "No")
    status_notice("danger" if result["alert"] else "success",
                  "Alerta según el modelo" if result["alert"] else "Sin alerta según el umbral",
                  "Revisar la operación: el score supera o iguala el umbral." if result["alert"] else
                  "El score está por debajo del umbral. Esto no garantiza que la operación esté libre de fraude.")
    ratio = result["score"] / result["threshold"] if result["threshold"] else 0
    level = "alto" if result["alert"] else ("medio" if ratio >= 0.5 else "bajo")
    verdict(level,
            "Operación sospechosa: revísala" if result["alert"] else ("Cerca del umbral: vigílala" if level == "medio" else "Operación sin señales de fraude"),
            f"El modelo le da un score de {result['score']:.3f}; la alerta salta desde {result['threshold']:.3f}.",
            value=result["score"], threshold=result["threshold"], scale=("0 · sin señales", "1 · muy sospechosa"),
            bullets=["El score ordena operaciones por sospecha; no es una probabilidad.",
                     "Para ver qué variables lo explican, abre la página Explicabilidad con los mismos datos."])
    st.caption(f"Modelo: {result['model_id']}")
    st.write("La alerta se activa cuando el score es mayor o igual al umbral.")
    with st.expander("Condiciones observadas de la entrada"):
        amount, balance = transaction["amount"], transaction["oldbalanceOrg"]
        st.write(f"Monto / (saldo + 1): {amount / (balance + 1):.4f}")
        st.write(f"Monto supera saldo: {'sí' if amount > balance else 'no'}.")
        st.caption("Estas condiciones describen las variables de entrada; no son atribuciones causales ni una explicación de la decisión del modelo.")

st.subheader("Evaluación del modelo cargado")
if st.button("Consultar métricas y versión"):
    evaluation = call_api("GET", "model")
    if evaluation is not None:
        st.caption(f"Modelo: {evaluation['model_id']}")
        if prediction and evaluation["model_id"] != prediction["result"]["model_id"]:
            st.warning("El modelo cambió desde la predicción mostrada. Vuelve a evaluar para comparar con estas métricas.")
        test = evaluation.get("test") or {}
        selected = test.get("classifier_selected")
        if selected:
            st.dataframe(pd.DataFrame([{
                "AP": selected["average_precision"], "Precisión": selected["precision"],
                "Recall": selected["recall"], "F1": selected["f1"],
                **selected["confusion"],
            }]), hide_index=True)
            st.caption("Evaluación temporal histórica del artefacto; no mide el desempeño de la transacción individual.")
        else:
            st.warning("El artefacto no incluye métricas de prueba.")
        st.json({key: evaluation.get(key) for key in
                 ("source", "training_input", "partitions", "versions", "threshold_selection", "limitations")})

st.subheader("Patrones descriptivos")
st.caption("Asociaciones históricas entre condiciones de entrada y la etiqueta de fraude. No son causas, atribuciones del modelo ni reglas de decisión bancaria.")
if st.button("Consultar patrones históricos"):
    patterns = call_api("GET", "patterns")
    if patterns is not None:
        st.caption(f"Modelo: {patterns['model_id']}")
        if prediction and patterns["model_id"] != prediction["result"]["model_id"]:
            st.warning("El modelo cambió desde la predicción mostrada. Vuelve a evaluar para comparar.")
        for name, title in (("train", "Entrenamiento"), ("validation", "Validación"), ("test", "Prueba")):
            part = patterns["partitions"][name]
            with st.expander(f"{title}: {part['rows']:,} operaciones", expanded=name == "test"):
                st.write(f"Prevalencia de fraude: {part['prevalence']:.4%}")
                st.dataframe(pd.DataFrame([
                    {"Regla": row["description"], "Coincidencias": row["matches"],
                     "Fraudes": row["fraud_matches"], "Soporte": f"{row['support']:.2%}",
                     "Confianza": f"{row['confidence']:.2%}" if row["confidence"] is not None else "N/D",
                     "Lift": f"{row['lift']:.2f}" if row["lift"] is not None else "N/D",
                     "Cobertura": f"{row['fraud_coverage']:.2%}" if row["fraud_coverage"] is not None else "N/D"} for row in part["rules"]
                ]), hide_index=True)
        st.caption("Soporte: fracción de operaciones que cumplen la regla. Confianza: proporción de fraude entre coincidencias. Lift: confianza / prevalencia. Cobertura: fracción de fraudes cubiertos. Las reglas se solapan y no se suman. Se definieron sin seleccionar por resultados en prueba.")

st.subheader("Asociaciones descubiertas automáticamente")
st.caption("Apriori sobre D1: candidatos en entrenamiento, selección en validación y evaluación posterior con reglas congeladas. No modifica el clasificador.")
partition = st.selectbox("Partición de asociaciones", ["test", "validation", "train", "stress"], key="associations_partition")
offset = st.number_input("Desplazamiento de reglas", min_value=0, step=20, key="associations_offset")
if st.button("Consultar asociaciones descubiertas", key="associations_query"):
    result = call_api("GET", "associations", params={"partition": partition, "limit": 20, "offset": offset})
    st.session_state["associations_result"] = result
associations = st.session_state.get("associations_result")
if associations:
    if associations["partition"] != partition or associations["offset"] != offset:
        st.warning("Las reglas conservadas corresponden a filtros anteriores; vuelve a consultar.")
    st.caption(f"Análisis: {associations['analysis_id']} · partición {associations['partition']} · {associations['total_rules']} reglas seleccionadas")
    if associations["rules"]:
        st.dataframe(pd.DataFrame([{"Regla": " y ".join(row["antecedent"]), "Soporte conjunto": row["support"],
                                   "Confianza": row["confidence"], "Lift": row["lift"],
                                   "Cobertura": row["fraud_coverage"]} for row in associations["rules"]]), hide_index=True)
    else:
        st.info("No hay reglas en esta página. Una selección vacía es un resultado válido con los umbrales fijados.")
    st.caption("Soporte conjunto: antecedente y fraude / filas. Las coberturas se solapan; la evaluación de la unión cuenta cada fila una vez.")
    st.json({key: associations[key] for key in ("evaluation", "dataset", "config", "diagnostic", "limitations")})

page_pager("fraude")
