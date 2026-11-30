"""Comunidades en la red de reclamos (productos, problemas, empresas) y en la red PaySim."""

from pathlib import Path
import tempfile

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from bankshield.dashboard_api import generated_caption, insight, table
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Comunidades | BankShield", page_icon=":material/groups:", layout="wide")
page_intro("comunidades")
st.caption("¿Qué productos, problemas y empresas están fuertemente conectados? ¿Qué comunidades aparecen?")

report = insight("graph_communities")
if report is None:
    st.stop()
generated_caption(report)
complaints, transactions = report["complaints_network"], report["transactions_network"]

tab_c, tab_t = st.tabs(["Red de reclamos (CFPB)", "Red de transacciones (PaySim)"])
with tab_c:
    columns = st.columns(4)
    columns[0].metric("Nodos", complaints["nodes"])
    columns[1].metric("Aristas", complaints["edges"])
    columns[2].metric("Comunidades (Louvain)", complaints["louvain"]["communities"])
    columns[3].metric("Modularidad", f"{complaints['louvain']['modularity']:.3f}")
    st.caption(f"Arista: {complaints['edge_rule']}. Propagación de etiquetas encuentra "
               f"{complaints['label_propagation']['communities']} comunidades (ARI con Louvain: {complaints['agreement_ari']:.3f}).")
    for community in complaints["communities"]:
        with st.expander(f"Comunidad {community['id']} · {community['size']} nodos · {', '.join(community['top_members'][:3])}"):
            for kind, values in community["by_kind"].items():
                st.markdown(f"**{kind}:** {', '.join(values)}")
    st.subheader("Relaciones más fuertes de productos")
    st.dataframe(table(complaints["strongest_relations"]), hide_index=True, width="stretch")
    st.subheader("Nodos más centrales (PageRank)")
    st.dataframe(table(complaints["central_nodes"], round_digits=5), hide_index=True, width="stretch")
    if st.toggle("Mostrar red interactiva (60 nodos más centrales)", key="show_network"):
        try:
            from pyvis.network import Network
            palette = ["#4285F4", "#34A853", "#FBBC05", "#EA4335", "#00BCD4", "#9C27B0", "#FF7043", "#607D8B"]
            net = Network(height="560px", width="100%", bgcolor="#FFFFFF", font_color="#3C4043")
            for node in complaints["visual"]["nodes"]:
                net.add_node(node["id"], label=node["label"], title=f"{node['kind']}: {node['label']} ({node['count']:,})",
                             color=palette[node["community"] % len(palette)], value=node["count"],
                             shape="dot" if node["kind"] != "product" else "diamond")
            for edge in complaints["visual"]["edges"]:
                net.add_edge(edge["source"], edge["target"], value=edge["weight"])
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "red.html"
                net.save_graph(str(path))
                components.html(path.read_text(encoding="utf-8"), height=580)
        except ImportError:
            st.warning("pyvis no está instalado en el panel.")
with tab_t:
    columns = st.columns(4)
    columns[0].metric("Operaciones", f"{transactions['rows']:,}")
    columns[1].metric("Nodos", f"{transactions['nodes']:,}")
    columns[2].metric("Comunidades (Louvain)", f"{transactions['louvain']['communities']:,}")
    columns[3].metric("Modularidad", f"{transactions['louvain']['modularity']:.3f}")
    st.info(transactions["interpretation"])
    st.caption(f"Steps {transactions['steps'][0]}–{transactions['steps'][1]}; grado medio {transactions['degree']['mean']:.2f}, "
               f"máximo {transactions['degree']['max']}; cuentas que son origen y destino: {transactions['origins_also_destinations']:,}.")
    rows = [{"Tamaño": c["size"], "Cuenta central": c["hub"], "Recepciones de la central": c["hub_in_degree"],
             "Operaciones": c["transactions"], "Monto": c["amount"], "Fraudes": c["fraud_transactions"],
             "Tipos": ", ".join(f"{k}:{v}" for k, v in c["types"].items())} for c in transactions["top_communities"]]
    st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
with st.expander("Limitaciones"):
    for item in report["limitations"]:
        st.markdown(f"- {item}")

page_pager("comunidades")
