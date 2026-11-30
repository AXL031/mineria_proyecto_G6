"""Tópicos (NMF vs LDA), términos relacionados y rasgos de las opiniones de reclamos."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, table
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Tópicos | BankShield", page_icon=":material/topic:", layout="wide")
page_intro("topicos")
st.caption("¿Qué temas aparecen con mayor frecuencia? ¿Qué términos se relacionan? ¿Cómo son las opiniones de los clientes?")

report = insight("text_topics")
if report is None:
    st.stop()
generated_caption(report)

columns = st.columns(4)
columns[0].metric("Narrativas disponibles", f"{report['narratives_available']:,}")
columns[1].metric("Muestra analizada", f"{report['sample_size']:,}")
columns[2].metric("Tópicos", report["n_topics"])
columns[3].metric("Modelo más coherente", report["best_by_coherence"].upper())
st.markdown(" → ".join(report["pipeline"]))

tab_topics, tab_terms, tab_opinions = st.tabs(["Tópicos", "Términos relacionados", "Opiniones y aspectos"])
with tab_topics:
    comparison = pd.DataFrame([{"Modelo": name.upper(), "Coherencia UMass": model["coherence_umass"],
                                "Diversidad": model["diversity"], "Segundos": model["seconds"]}
                               for name, model in report["models"].items()]).round(4)
    st.dataframe(comparison, hide_index=True, width="stretch")
    st.caption("Coherencia UMass: más alta (menos negativa) indica términos que co-ocurren. Diversidad: fracción de términos únicos entre tópicos.")
    model = st.radio("Modelo", list(report["models"]), horizontal=True, format_func=str.upper, key="topic_model")
    topics = report["models"][model]["topics"]
    frame = pd.DataFrame([{"Tópico": f"T{t['id']}: {t['label']}", "Participación": t["share"],
                           "Términos": ", ".join(t["terms"]),
                           "Productos dominantes": ", ".join(f"{k} ({v:.0%})" for k, v in t["top_products"].items())}
                          for t in topics]).sort_values("Participación", ascending=False)
    st.altair_chart(alt.Chart(frame).mark_bar().encode(x=alt.X("Participación:Q", axis=alt.Axis(format="%")),
                                                       y=alt.Y("Tópico:N", sort="-x", axis=alt.Axis(labelLimit=320))), width="stretch")
    st.dataframe(frame, hide_index=True, width="stretch")
with tab_terms:
    for seed, related in report["related_terms"].items():
        st.markdown(f"**{seed}** → " + ", ".join(f"{r['term']} ({r['cosine']:.2f})" for r in related))
    st.caption("Similitud coseno entre columnas TF-IDF: términos que aparecen en los mismos reclamos.")
with tab_opinions:
    opinions = report["opinions"]
    columns = st.columns(3)
    columns[0].metric("Palabras (mediana)", f"{opinions['words']['median']:.0f}")
    columns[1].metric("Censuras XXXX por reclamo", f"{opinions['redactions_mean']:.2f}")
    columns[2].metric("Términos negativos / 100 palabras", f"{opinions['negative_terms_per_100_words']:.2f}")
    aspects = pd.DataFrame([{"Aspecto": k, "Reclamos que lo mencionan": v["share"],
                             "Respuesta a tiempo": v["timely_response_rate"]} for k, v in opinions["aspects"].items()])
    st.altair_chart(alt.Chart(aspects).mark_bar().encode(
        x=alt.X("Reclamos que lo mencionan:Q", axis=alt.Axis(format="%")), y=alt.Y("Aspecto:N", sort="-x")), width="stretch")
    st.dataframe(aspects.round(4), hide_index=True, width="stretch")
    st.markdown("**Por producto**")
    st.dataframe(table(opinions["by_product"], round_digits=2), hide_index=True, width="stretch")
with st.expander("Limitaciones"):
    for item in report["limitations"]:
        st.markdown(f"- {item}")

page_pager("topicos")
