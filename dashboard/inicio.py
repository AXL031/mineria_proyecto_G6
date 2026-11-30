"""Portada de BankShield Analytics (página de inicio de la navegación)."""

import streamlit as st
from bankshield.ui import nav_link, page_guide, configure_page, module_cards, page_header, status_notice
from bankshield.ux import page_pager, stage_bar

configure_page(
    page_title="BankShield Analytics",
    page_icon="🛡",
    layout="wide",
    initial_sidebar_state="expanded",
)

stage_bar("inicio")
page_header(
    "BankShield Analytics",
    "Plataforma académica de minería de datos y analítica financiera: fraude, riesgo, "
    "redes, pronósticos, reclamos, segmentos y regresión sobre datos públicos y simulados.",
    eyebrow="Proyecto grupal de Minería de Datos · G6",
    highlight="Analytics",
    badges=(
        ("database", "PaySim · CFPB · Riesgo crediticio"),
        ("network", "API REST + panel"),
        ("info", "Resultados exploratorios", "yellow"),
    ),
)

status_notice(
    "warning",
    "Aviso académico",
    "Los módulos operan sobre datasets públicos y simulados (PaySim). Las predicciones y "
    "métricas son exploratorias y de apoyo a la decisión; no describen clientes reales.",
)

page_guide("inicio", open_=True)
st.subheader(":material/rocket_launch: Empieza aquí")
start_cols = st.columns(4)
for column, (page, label, icon_name) in zip(start_cols, [
        ("pages/00_como_funciona.py", "Cómo funciona", ":material/auto_stories:"),
        ("pages/01_fraude.py", "Evaluar una operación", ":material/shield:"),
        ("pages/13_explicabilidad.py", "Explicar una predicción", ":material/psychology:"),
        ("pages/14_monitoreo.py", "Ver el monitoreo", ":material/monitoring:")]):
    with column.container(border=True):
        nav_link(page, label, icon_name)

st.subheader(":material/apps: Módulos de la plataforma")
module_cards([
    {"icon": "shield", "tone": "red", "title": "Detección de fraude",
     "text": "Evalúa una operación con el modelo supervisado, su umbral, sus métricas y las asociaciones descubiertas."},
    {"icon": "credit-card", "tone": "blue", "title": "Riesgo crediticio",
     "text": "Probabilidad calibrada de impago y factores que explican cada solicitud."},
    {"icon": "network", "tone": "green", "title": "Redes de transacciones",
     "text": "Topología nameOrig → nameDest, patrones atípicos, subgrafos y comparación red vs volumen."},
    {"icon": "trending-up", "tone": "yellow", "title": "Pronósticos de flujo",
     "text": "Proyección del volumen o monto por hora y monitoreo del cambio histórico."},
    {"icon": "message", "tone": "cyan", "title": "Reclamos y NLP",
     "text": "Producto sugerido por narrativa, tendencias y ejemplos de errores de CFPB."},
    {"icon": "layers", "tone": "green", "title": "Segmentos de cuentas",
     "text": "Agrupamiento de cuentas destino reincidentes sin usar la etiqueta de fraude."},
    {"icon": "line-chart", "tone": "blue", "title": "Regresión del monto",
     "text": "Estimación del monto transaccional por tipo de operación y saldo previo."},
    {"icon": "network", "tone": "yellow", "title": "Asociaciones y comunidades",
     "text": "Apriori, FP-Growth y ECLAT comparados; comunidades de productos y problemas de reclamos."},
    {"icon": "layers", "tone": "cyan", "title": "Valor y clustering",
     "text": "RFM, LRFM, CLV, ABC/XYZ y comparación de K-Means, jerárquico, DBSCAN y K-Medoids."},
    {"icon": "message", "tone": "red", "title": "Tópicos y opiniones",
     "text": "Temas NMF/LDA, términos relacionados y aspectos mencionados en los reclamos."},
    {"icon": "shield", "tone": "green", "title": "Modelos, explicabilidad y monitoreo",
     "text": "Comparación de modelos, SHAP/LIME, deriva de datos, versiones y auditoría de la API."},
])

st.subheader(":material/explore: Cómo navegar")
col_steps, col_tip = st.columns([3, 2], gap="large")
with col_steps:
    st.markdown(
        """
        1. **Elige un módulo** en el menú lateral; cada página consume la API de BankShield.
        2. **Ajusta los parámetros** de la página (muestra, umbrales, formulario) y consulta los resultados.
        3. **Revisa los avisos** de cada módulo: indican el alcance y los límites de los datos.
        4. **Contrasta** las métricas con la documentación en `docs/` antes de interpretarlas.
        5. En **Fraude** consulta las asociaciones descubiertas (Apriori, FP-Growth y ECLAT); en **Regresión**, la comparación de candidatos.
        """
    )
with col_tip:
    with st.container(border=True):
        st.markdown("**:material/hub: Redes y grafos**")
        st.markdown(
            "Métricas topológicas, explorador interactivo de subgrafos, patrones de abanico y "
            "concentración, ranking por PageRank y comparación justa red vs referencia por volumen."
        )

st.divider()
st.caption("BankShield Analytics v0.1.0 — Proyecto Grupal de Minería de Datos (G6)")

page_pager("inicio")
