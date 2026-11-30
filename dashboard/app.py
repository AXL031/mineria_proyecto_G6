"""Punto de entrada del panel: navegación por secciones con títulos e iconos.

``scripts/start_demo.ps1`` ejecuta ``streamlit run dashboard/app.py``. Cada
página sigue siendo un script independiente que llama a ``configure_page``;
este archivo solo define el menú y conserva las rutas existentes.
"""

from pathlib import Path

import streamlit as st
from bankshield.ui import inject_design
from bankshield.ux import enhance

HERE = Path(__file__).resolve().parent

# El estilo se emite antes de cada página para que no se pierda al navegar.
inject_design()
enhance()
st.logo(str(HERE / "assets/bankshield-logo.svg"), size="large")

PAGES = {
    "": [
        st.Page("inicio.py", title="Inicio", icon=":material/home:", default=True),
        st.Page("pages/00_como_funciona.py", title="Cómo funciona", icon=":material/auto_stories:", url_path="como-funciona"),
    ],
    "Riesgo y fraude": [
        st.Page("pages/01_fraude.py", title="Detección de fraude", icon=":material/shield:", url_path="fraude"),
        st.Page("pages/02_credito.py", title="Riesgo crediticio", icon=":material/credit_card:", url_path="credito"),
        st.Page("pages/07_regresion.py", title="Regresión del monto", icon=":material/stacked_line_chart:", url_path="regresion"),
    ],
    "Transacciones": [
        st.Page("pages/03_redes.py", title="Redes de transacciones", icon=":material/hub:", url_path="redes"),
        st.Page("pages/04_pronosticos.py", title="Pronósticos", icon=":material/trending_up:", url_path="pronosticos"),
        st.Page("pages/06_segmentos.py", title="Segmentos de cuentas", icon=":material/category:", url_path="segmentos"),
    ],
    "Texto": [
        st.Page("pages/05_reclamos.py", title="Reclamos y NLP", icon=":material/forum:", url_path="reclamos"),
        st.Page("pages/11_topicos.py", title="Tópicos y opiniones", icon=":material/topic:", url_path="topicos"),
    ],
    "Minería de patrones": [
        st.Page("pages/08_asociaciones.py", title="Reglas de asociación", icon=":material/link:", url_path="asociaciones"),
        st.Page("pages/09_valor_clientes.py", title="Valor y clustering", icon=":material/diamond:", url_path="valor"),
        st.Page("pages/10_comunidades.py", title="Comunidades", icon=":material/groups:", url_path="comunidades"),
    ],
    "Modelos y gobierno": [
        st.Page("pages/12_modelos.py", title="Modelos y preparación", icon=":material/science:", url_path="modelos"),
        st.Page("pages/13_explicabilidad.py", title="Explicabilidad", icon=":material/psychology:", url_path="explicabilidad"),
        st.Page("pages/14_monitoreo.py", title="Monitoreo y auditoría", icon=":material/monitoring:", url_path="monitoreo"),
    ],
}

st.navigation(PAGES, position="sidebar").run()
