"""Valor de cuentas (RFM, LRFM, CLV, ABC/XYZ) y comparación de cuatro algoritmos de clustering."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, table
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Valor y clustering | BankShield", page_icon=":material/diamond:", layout="wide")
page_intro("valor")
st.caption("¿Qué tipos de cuentas existen y cuáles aportan más valor? Cuentas destino reincidentes de PaySim.")
st.info("Adaptación bancaria del RFM de e-commerce: la «compra» es una operación recibida. El clustering no usa la etiqueta de fraude.")

report = insight("customer_value")
if report is None:
    st.stop()
generated_caption(report)
clustering = report["clustering"]

columns = st.columns(4)
columns[0].metric("Cuentas analizadas", f"{report['accounts']:,}")
columns[1].metric("Días observados", report["observed_days"])
columns[2].metric("Mejor algoritmo (silueta)", clustering["best_by_silhouette"] or "N/D")
columns[3].metric("Horizonte CLV", f"{report['horizon_days']} días")

tab_rfm, tab_abc, tab_cluster, tab_top = st.tabs(["Segmentos RFM", "ABC / XYZ", "Clustering", "Cuentas de mayor CLV"])
with tab_rfm:
    segments = table(report["rfm_segments"], {"rfm_segment": "Segmento", "accounts": "Cuentas",
                                             "recency_days": "Recencia (días, mediana)", "frequency": "Frecuencia (mediana)",
                                             "monetary": "Monto (mediana)", "clv": "CLV (mediana)", "fraud_rate": "Tasa de fraude"}, 2)
    left, right = st.columns([3, 2])
    left.dataframe(segments, hide_index=True, width="stretch")
    right.altair_chart(alt.Chart(segments).mark_arc(innerRadius=50).encode(
        theta="Cuentas:Q", color="Segmento:N", tooltip=["Segmento", "Cuentas"]), width="stretch")
    with st.expander("Definiciones"):
        for key, value in report["definitions"].items():
            st.markdown(f"- **{key}:** {value}")
with tab_abc:
    abc = table(report["abc"], {"accounts": "Cuentas", "monetary": "Monto total", "monetary_share": "Participación"})
    st.dataframe(abc, hide_index=True, width="stretch")
    matrix = pd.DataFrame(report["abc_xyz_matrix"]).T.fillna(0).astype(int)
    st.markdown("**Matriz ABC (valor) × XYZ (estabilidad semanal)**")
    st.dataframe(matrix, width="stretch")
with tab_cluster:
    methods = pd.DataFrame([{"Algoritmo": name, "Grupos": v["clusters"], "Silueta": v.get("silhouette"),
                             "Davies-Bouldin": v.get("davies_bouldin"), "Calinski-Harabasz": v.get("calinski_harabasz"),
                             "Ruido": v["noise_share"], "Segundos": v["seconds"]}
                            for name, v in clustering["methods"].items()]).round(4)
    st.dataframe(methods, hide_index=True, width="stretch")
    st.caption(f"Muestra de {clustering['sample_size']:,} cuentas; espacio: {', '.join(clustering['feature_space'])}. "
               f"Mejor k por silueta en K-Means: {clustering['k_selection']['best_k_by_silhouette']}; se compara con k=4 "
               "para mapear los cuatro segmentos de negocio. Silueta y Calinski-Harabasz: mayor es mejor; Davies-Bouldin: menor es mejor.")
    st.markdown("**Acuerdo entre algoritmos (ARI)**")
    st.dataframe(pd.DataFrame([{"Par": k, "ARI": round(v, 4)} for k, v in clustering["agreement_ari"].items()]),
                 hide_index=True, width="stretch")
    method = st.selectbox("Algoritmo a visualizar", list(clustering["methods"]), key="cluster_method")
    scatter = pd.DataFrame(clustering["scatter"])
    scatter["grupo"] = scatter[method].astype(str)
    st.altair_chart(alt.Chart(scatter).mark_circle(size=28, opacity=0.6).encode(
        x=alt.X("pc1:Q", title="Componente principal 1"), y=alt.Y("pc2:Q", title="Componente principal 2"),
        color=alt.Color("grupo:N", title="Grupo")), width="stretch")
    profile = table(clustering["profiles"][method], {"segment": "Segmento", "accounts": "Cuentas", "cluster": "Grupo"}, 2)
    st.dataframe(profile, hide_index=True, width="stretch")
with tab_top:
    st.dataframe(table(report["top_clv_accounts"], round_digits=2), hide_index=True, width="stretch")
with st.expander("Limitaciones"):
    for item in report["limitations"]:
        st.markdown(f"- {item}")

page_pager("valor")
