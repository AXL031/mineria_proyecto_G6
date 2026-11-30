"""Monitoreo (deriva y desempeño), decisión de reentrenamiento y auditoría de la API."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, request_json
from bankshield.ui import configure_page, page_guide, status_notice
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Monitoreo | BankShield", page_icon=":material/monitoring:", layout="wide")
page_intro("monitoreo")
st.caption("Datos nuevos → pipeline → modelo → predicción → monitoreo → ¿deriva? → reentrenamiento → nueva versión.")

drift = insight("drift")
tab_drift, tab_perf, tab_audit = st.tabs(["Deriva de datos", "Desempeño y reentrenamiento", "Auditoría de la API"])
with tab_drift:
    if drift:
        generated_caption(drift)
        paysim = drift["paysim"]
        st.caption(f"Referencia: {paysim['reference']}. Umbrales PSI: estable {drift['thresholds']['psi_stable']}, "
                   f"moderada {drift['thresholds']['psi_moderate']}, significativa {drift['thresholds']['psi_significant']}.")
        rows = [{"Partición": name, "Variable": r["feature"], "PSI": r["psi"], "Nivel": r["level"],
                 "KS": r.get("ks_statistic")} for name, part in paysim["partitions"].items() for r in part]
        frame = pd.DataFrame(rows).round(4)
        st.dataframe(frame, hide_index=True, width="stretch")
        frame["Serie"] = frame["Partición"] + " · " + frame["Variable"]
        levels = alt.Scale(domain=["estable", "moderada", "significativa"], range=["#34A853", "#FBBC05", "#EA4335"])
        st.altair_chart(alt.Chart(frame).mark_bar().encode(
            x=alt.X("PSI:Q", scale=alt.Scale(type="symlog")), y=alt.Y("Serie:N", sort=None, title=None),
            color=alt.Color("Nivel:N", scale=levels), tooltip=["Partición", "Variable", "PSI", "Nivel", "KS"]), width="stretch")
        st.markdown("**PSI diario del monto (test y stress frente a train)**")
        timeline = pd.DataFrame(paysim["daily_psi"]["amount"])
        if not timeline.empty:
            base = alt.Chart(timeline).encode(x=alt.X("window:Q", title="Día simulado"))
            rule = alt.Chart(pd.DataFrame({"y": [0.25]})).mark_rule(color="#EA4335", strokeDash=[4, 4]).encode(y="y:Q")
            st.altair_chart(base.mark_line(point=True).encode(y=alt.Y("psi:Q", title="PSI")) + rule, width="stretch")
        complaints = drift.get("complaints", {})
        if "by_year" in complaints:
            st.markdown(f"**Reclamos: mezcla de productos por año frente a {complaints['reference_year']}**")
            st.bar_chart(pd.DataFrame(complaints["by_year"]).set_index("year")["psi"])
with tab_perf:
    if drift:
        decision = drift["paysim"]["decision"]
        if decision["retrain_recommended"]:
            status_notice("warning", "Reentrenamiento recomendado", "; ".join(decision["reasons"]))
        else:
            status_notice("success", "Sin necesidad de reentrenar", "Ninguna regla de la política se activó.")
        st.caption(decision["policy"] + " Ejecutar `python scripts/retrain_pipeline.py --execute`.")
        alt_decision = drift["paysim"].get("decision_without_stress")
        if alt_decision:
            st.caption("Sin el tramo stress: " + ("reentrenar" if alt_decision["retrain_recommended"] else "estable") + ".")
        performance = drift["paysim"].get("fraud_performance") or {}
        if "by_day" in performance:
            daily = pd.DataFrame(performance["by_day"])
            st.markdown(f"**Modelo de fraude `{performance['model_id'][:12]}…` por día simulado**")
            st.line_chart(daily.set_index("day")[["pr_auc", "recall"]])
            st.dataframe(daily.round(4), hide_index=True, width="stretch")
        elif "error" in performance:
            st.warning(performance["error"])
        st.markdown("**Flujo operativo**")
        st.markdown(" → ".join(drift["operation"]))
    status = request_json("GET", "/api/monitoring/status")
    if status:
        st.markdown("**Versiones vigentes**")
        st.dataframe(pd.DataFrame(status["models"]), hide_index=True, width="stretch")
with tab_audit:
    limit = st.slider("Eventos recientes", 10, 200, 50, key="audit_limit")
    audit = request_json("GET", f"/api/audit?limit={limit}")
    if audit:
        columns = st.columns(3)
        columns[0].metric("Llamadas registradas", f"{audit['total']:,}")
        columns[1].metric("p95 de latencia (ms)", "N/D" if audit["p95_duration_ms"] is None else f"{audit['p95_duration_ms']:.1f}")
        columns[2].metric("Errores 5xx", sum(v for k, v in audit["by_status"].items() if k.startswith("5")))
        st.caption(audit["privacy"])
        left, right = st.columns(2)
        left.bar_chart(pd.Series(audit["by_path"], name="Llamadas"))
        right.bar_chart(pd.Series(audit["by_status"], name="Respuestas"))
        st.dataframe(pd.DataFrame(audit["events"]), hide_index=True, width="stretch")

page_pager("monitoreo")
