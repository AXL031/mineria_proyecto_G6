"""Comparación de Apriori, FP-Growth y ECLAT sobre las mismas cestas de D1."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, table
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Asociaciones | BankShield", page_icon=":material/link:", layout="wide")
page_intro("asociaciones")
st.caption("¿Qué condiciones de una operación aparecen juntas? Cestas de ítems discretos de D1 (PaySim), minadas en train y medidas en test.")
st.info("Las reglas son asociaciones históricas en datos simulados: no son causas ni reglas de decisión.")

report = insight("associations_comparison")
if report is None:
    st.stop()
generated_caption(report)

columns = st.columns(4)
columns[0].metric("Operaciones de train", f"{report['transactions']:,}")
columns[1].metric("Cestas distintas", f"{report['distinct_baskets']:,}")
columns[2].metric("Conjuntos frecuentes", f"{report['runs']['apriori']['itemsets']:,}")
columns[3].metric("Reglas", f"{report['total_rules']:,}")
st.success(report["conclusion"])

st.subheader("Costo de cada algoritmo")
rows = []
for label, runs, agreement in (("Cestas agregadas (train completo)", report["runs"], report["agreement"]),
                               (f"Muestra sin agregar ({report['unaggregated_sample']['transactions']:,} filas)",
                                report["unaggregated_sample"]["runs"], report["unaggregated_sample"]["agreement"])):
    for name, run in runs.items():
        rows.append({"Escenario": label, "Algoritmo": name, "Segundos": run["seconds"], "Itemsets": run["itemsets"],
                     "Reglas": run.get("rules"), "Mismos conteos que Apriori": agreement[name]["same_counts"],
                     "Trabajo": ", ".join(f"{k}={v}" for k, v in run["work"].items())})
frame = pd.DataFrame(rows)
st.dataframe(frame, hide_index=True, width="stretch")
for column, (scenario, part) in zip(st.columns(2), frame.groupby("Escenario", sort=False)):
    column.markdown(f"**{scenario}**")
    column.altair_chart(alt.Chart(part).mark_bar().encode(
        x=alt.X("Segundos:Q", title="Segundos (menor es mejor)"), y=alt.Y("Algoritmo:N", sort="x", title=None),
        color=alt.Color("Algoritmo:N", legend=None), tooltip=["Algoritmo", "Segundos", "Itemsets"]).properties(height=150),
        width="stretch")
st.caption("Apriori recorre los datos una vez por nivel; FP-Growth comprime las cestas en un árbol de prefijos; "
           "ECLAT intersecta listas de transacciones (formato vertical). Los tres devuelven los mismos conjuntos.")

config = report["config"]
st.subheader("Reglas con mayor lift")
st.caption(f"Soporte mínimo {config['comparison_min_support']}, confianza mínima {config['comparison_min_confidence']}, "
           f"lift mínimo {config['comparison_min_lift']}, hasta {config['comparison_max_len']} ítems.")


def rules_frame(rules):
    return pd.DataFrame([{"Si": " y ".join(rule["antecedent"]), "Entonces": rule["consequent"],
                          "Soporte": rule["support"], "Confianza": rule["confidence"], "Lift": rule["lift"],
                          "Confianza test": rule["test"]["confidence"], "Lift test": rule["test"]["lift"]}
                         for rule in rules]).round(4)


tab_all, tab_fraud = st.tabs(["Todas las reglas", "Reglas que terminan en fraude"])
with tab_all:
    st.dataframe(rules_frame(report["top_rules"]), hide_index=True, width="stretch")
with tab_fraud:
    if report["fraud_rules"]:
        st.dataframe(rules_frame(report["fraud_rules"]), hide_index=True, width="stretch")
    else:
        st.warning("Ninguna regla hacia fraude supera los umbrales fijados.")
with st.expander("Limitaciones"):
    for item in report["limitations"]:
        st.markdown(f"- {item}")

page_pager("asociaciones")
