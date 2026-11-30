"""Cómo funciona BankShield: flujo de datos animado y funcionalidades implementadas."""

import json

import requests
import streamlit as st
import streamlit.components.v1 as components

from bankshield.dashboard_api import API_URL
from bankshield.ui import configure_page, live_badge, nav_link, page_header
from bankshield.ux import glossary, page_pager, stage_bar

configure_page(page_title="Cómo funciona | BankShield", page_icon=":material/auto_stories:", layout="wide")
stage_bar("como_funciona")
page_header("Cómo funciona BankShield", "Del dato crudo a la decisión explicada: así viaja la información por la "
            "plataforma y estas son todas las funcionalidades implementadas.", eyebrow="Guía de la plataforma",
            highlight="BankShield", badges=[("database", "3 fuentes públicas"), ("network", "API REST + panel"),
                                            ("sparkles", "15 técnicas de minería", "green")])


@st.cache_data(ttl=30, show_spinner=False)
def api_status():
    try:
        root = requests.get(f"{API_URL}/", timeout=4).json()
        paths = requests.get(f"{API_URL}/openapi.json", timeout=4).json()["paths"]
        catalog = requests.get(f"{API_URL}/api/insights", timeout=4).json()["insights"]
        return {"online": True, "modules": len(root.get("modules", [])), "endpoints": len(paths),
                "reports": sum(1 for item in catalog if item["available"]), "reports_total": len(catalog)}
    except (requests.RequestException, ValueError, KeyError):
        return {"online": False, "modules": 10, "endpoints": 0, "reports": 0, "reports_total": 9}


status = api_status()
st.markdown(live_badge(status["online"]), unsafe_allow_html=True)

STATS = [
    {"value": 6362620, "label": "operaciones PaySim analizadas"},
    {"value": 555957, "label": "reclamos CFPB procesados"},
    {"value": 32581, "label": "solicitudes de crédito"},
    {"value": 16, "label": "páginas en el panel"},
    {"value": status["endpoints"] or 40, "label": "endpoints de la API"},
    {"value": 9, "label": "reportes de cierre"},
]

STAGES = [
    ("Fuentes", "PaySim · Crédito · CFPB", "#4285F4"),
    ("Bronze", "CSV originales e inmutables (Git LFS)", "#607D8B"),
    ("Silver", "Limpieza, tipos, calidad y huellas", "#00BCD4"),
    ("Gold", "Marts, variables y particiones temporales", "#FBBC05"),
    ("Modelos", "Entrenamiento y análisis offline", "#34A853"),
    ("API", "FastAPI lee artefactos versionados", "#EA4335"),
    ("Panel", "Streamlit: visualiza, explica y monitorea", "#9C27B0"),
]

FLOW_HTML = """
<!DOCTYPE html><html><head><style>
  :root { --ease: cubic-bezier(0.2, 0, 0, 1); }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: Roboto, Arial, sans-serif; color: #3C4043; background: transparent; }
  .stats { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; margin-bottom: 22px; }
  .stat { background: #fff; border: 1px solid #E3E6EA; border-radius: 12px; padding: 14px 12px; text-align: center;
          box-shadow: 0 2px 4px rgba(0,0,0,.08); opacity: 0; transform: translateY(14px);
          animation: rise .6s var(--ease) forwards; }
  .stat b { display: block; font-size: 1.55rem; font-weight: 700;
            background: linear-gradient(90deg, #4285F4, #34A853); -webkit-background-clip: text; background-clip: text; color: transparent; }
  .stat span { font-size: .78rem; color: #5F6368; }
  .flow { position: relative; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; padding: 26px 4px 8px; }
  .track { position: absolute; left: 7%; right: 7%; top: 58px; height: 4px; border-radius: 4px; background: #E3E6EA; overflow: hidden; }
  .track::after { content: ''; position: absolute; inset: 0; width: 30%;
                  background: linear-gradient(90deg, transparent, #4285F4, #34A853, transparent);
                  animation: flow 2.8s linear infinite; }
  .node { position: relative; text-align: center; opacity: 0; transform: translateY(18px) scale(.95);
          animation: rise .55s var(--ease) forwards; cursor: default; }
  .dot { width: 64px; height: 64px; margin: 0 auto 10px; border-radius: 50%; display: grid; place-items: center;
         color: #fff; font-weight: 700; font-size: .95rem; box-shadow: 0 6px 16px rgba(60,64,67,.18);
         transition: transform .35s var(--ease), box-shadow .35s var(--ease); position: relative; z-index: 1; }
  .dot::after { content: ''; position: absolute; inset: -6px; border-radius: 50%; border: 2px solid var(--c); opacity: 0;
                animation: ping 3.2s ease-out infinite; }
  .node:hover .dot { transform: translateY(-6px) scale(1.08); box-shadow: 0 12px 24px rgba(60,64,67,.25); }
  .node h4 { margin: 0 0 4px; font-size: .95rem; }
  .node p { margin: 0; font-size: .76rem; color: #5F6368; line-height: 1.35; }
  .particle { position: absolute; top: 52px; width: 14px; height: 14px; border-radius: 50%;
              background: radial-gradient(circle, #fff 0 25%, #4285F4 30% 100%); box-shadow: 0 0 10px #4285F4;
              animation: travel 5.6s linear infinite; z-index: 2; }
  .particle.p2 { animation-delay: -1.9s; background: radial-gradient(circle, #fff 0 25%, #34A853 30% 100%); box-shadow: 0 0 10px #34A853; }
  .particle.p3 { animation-delay: -3.8s; background: radial-gradient(circle, #fff 0 25%, #FBBC05 30% 100%); box-shadow: 0 0 10px #FBBC05; }
  @keyframes rise { to { opacity: 1; transform: none; } }
  @keyframes flow { from { left: -30%; } to { left: 100%; } }
  @keyframes travel { from { left: 6%; opacity: 0; } 8% { opacity: 1; } 92% { opacity: 1; } to { left: 92%; opacity: 0; } }
  @keyframes ping { 0% { opacity: .55; transform: scale(.9); } 70%, 100% { opacity: 0; transform: scale(1.35); } }
  @media (max-width: 760px) { .stats { grid-template-columns: repeat(2, 1fr); } .flow { grid-template-columns: repeat(2, 1fr); }
                              .track, .particle { display: none; } }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; opacity: 1 !important; transform: none !important; } }
</style></head><body>
<div class="stats" id="stats"></div>
<div class="flow" id="flow"><div class="track"></div>
  <div class="particle"></div><div class="particle p2"></div><div class="particle p3"></div></div>
<script>
const STATS = __STATS__, STAGES = __STAGES__;
const fmt = n => n.toLocaleString('es-CO');
const statsEl = document.getElementById('stats');
STATS.forEach((s, i) => {
  const d = document.createElement('div'); d.className = 'stat'; d.style.animationDelay = (i * 90) + 'ms';
  d.innerHTML = '<b data-v="' + s.value + '">0</b><span>' + s.label + '</span>'; statsEl.appendChild(d);
});
const flow = document.getElementById('flow');
STAGES.forEach((s, i) => {
  const n = document.createElement('div'); n.className = 'node'; n.style.animationDelay = (300 + i * 140) + 'ms';
  n.innerHTML = '<div class="dot" style="background:' + s[2] + ';--c:' + s[2] + '">' + (i + 1) + '</div><h4>' + s[0] + '</h4><p>' + s[1] + '</p>';
  flow.appendChild(n);
});
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.stat b').forEach(el => {
  const target = Number(el.dataset.v); if (reduce) { el.textContent = fmt(target); return; }
  const start = performance.now(), dur = 1600;
  const step = t => { const p = Math.min(1, (t - start) / dur), e = 1 - Math.pow(1 - p, 3);
    el.textContent = fmt(Math.round(target * e)); if (p < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
});
</script></body></html>
"""

components.html(FLOW_HTML.replace("__STATS__", json.dumps(STATS)).replace("__STAGES__", json.dumps(STAGES)), height=330)

st.subheader(":material/route: El recorrido en cuatro pasos")
steps = st.columns(4)
for column, (title, text) in zip(steps, [
        ("1 · Preparar", "Los CSV originales se validan, limpian y transforman con scripts reproducibles; cada salida guarda su huella SHA-256."),
        ("2 · Aprender", "Modelos y análisis se entrenan offline con particiones temporales: train para ajustar, validation para elegir, test para medir."),
        ("3 · Servir", "La API responde en milisegundos leyendo artefactos versionados; nunca entrena durante una consulta."),
        ("4 · Explicar y vigilar", "Cada predicción se puede explicar con SHAP/LIME y la deriva de los datos se monitorea para decidir reentrenar.")]):
    with column.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(text)

st.subheader(":material/apps: Funcionalidades implementadas")
st.caption("Pulsa cualquier tarjeta para ir a la página.")
FEATURES = [
    ("Riesgo y fraude", [
        ("pages/01_fraude.py", "Detección de fraude", ":material/shield:", "Score supervisado con umbral elegido en validación y asociaciones Apriori."),
        ("pages/02_credito.py", "Riesgo crediticio", ":material/credit_card:", "Probabilidad calibrada de impago y factores por oclusión."),
        ("pages/07_regresion.py", "Regresión del monto", ":material/stacked_line_chart:", "Referencia por tipo, Ridge y boosting comparados en tres particiones.")]),
    ("Transacciones", [
        ("pages/03_redes.py", "Redes de transacciones", ":material/hub:", "Grafo dirigido, PageRank, patrones y comparación justa red vs volumen."),
        ("pages/04_pronosticos.py", "Pronósticos", ":material/trending_up:", "Naive, estacional, Holt-Winters y ARIMA/SARIMA con backtesting."),
        ("pages/06_segmentos.py", "Segmentos de cuentas", ":material/category:", "K-Means sin etiqueta de fraude, con estabilidad ARI.")]),
    ("Texto", [
        ("pages/05_reclamos.py", "Reclamos y NLP", ":material/forum:", "Producto sugerido por la narrativa con TF-IDF y regresión logística."),
        ("pages/11_topicos.py", "Tópicos y opiniones", ":material/topic:", "NMF vs LDA, términos relacionados y aspectos de opinión.")]),
    ("Minería de patrones", [
        ("pages/08_asociaciones.py", "Reglas de asociación", ":material/link:", "Apriori, FP-Growth y ECLAT: mismos resultados, distinto costo."),
        ("pages/09_valor_clientes.py", "Valor y clustering", ":material/diamond:", "RFM, LRFM, CLV, ABC/XYZ y cuatro algoritmos de clustering."),
        ("pages/10_comunidades.py", "Comunidades", ":material/groups:", "Louvain y propagación de etiquetas en productos y problemas.")]),
    ("Modelos y gobierno", [
        ("pages/12_modelos.py", "Modelos y preparación", ":material/science:", "Calidad, SMOTE/ADASYN, VIF, PCA/LDA/QDA y 7 clasificadores."),
        ("pages/13_explicabilidad.py", "Explicabilidad", ":material/psychology:", "SHAP exacto, LIME e importancia por permutación en vivo."),
        ("pages/14_monitoreo.py", "Monitoreo y auditoría", ":material/monitoring:", "Deriva PSI/KS, reentrenamiento, versiones y auditoría.")]),
]
for group, items in FEATURES:
    st.markdown(f"##### {group}")
    columns = st.columns(3)
    for column, (page, title, icon_name, text) in zip(columns, items):
        with column.container(border=True):
            nav_link(page, title, icon_name)
            st.caption(text)

st.subheader(":material/checklist: Técnicas de la propuesta cubiertas")
TECHNIQUES = {
    "Asociación": "Apriori · FP-Growth · ECLAT · soporte, confianza y lift",
    "Clustering": "K-Means · jerárquico Ward · DBSCAN · K-Medoids · RFM · LRFM · CLV · ABC/XYZ",
    "Series temporales": "Naive · estacional · Holt-Winters · ARIMA/SARIMA · backtesting",
    "Grafos": "PageRank · patrones fan-in/fan-out · Louvain · propagación de etiquetas",
    "Regresión": "Lineal · Ridge · Lasso · Elastic Net · Random Forest · boosting · XGBoost",
    "Clasificación": "Logística · Naive Bayes · Random Forest · Gradient Boosting · XGBoost · SVM",
    "Texto": "Limpieza · tokenización · stopwords · TF-IDF · NMF · LDA · aspectos",
    "Ingeniería de características": "Nuevas variables · colinealidad/VIF · selección · PCA · LDA · QDA",
    "Preparación": "Faltantes · duplicados · IQR · Z-score · escalado · codificación · SMOTE · ADASYN",
    "Explicabilidad": "SHAP · LIME · importancia por permutación",
    "Monitoreo": "PSI · Kolmogorov-Smirnov · reentrenamiento · versionado · logging · auditoría",
}
left, right = st.columns(2)
for index, (area, text) in enumerate(TECHNIQUES.items()):
    (left if index % 2 == 0 else right).markdown(f":material/check_circle: **{area}** — {text}")

with st.expander("Arquitectura técnica"):
    st.markdown(
        "- **Datos:** Bronze → Silver → Gold en Parquet, con contratos, controles de calidad y huellas SHA-256.\n"
        "- **Entrenamiento:** scripts en `scripts/`, lógica en `src/bankshield/`; nada se entrena durante una consulta.\n"
        "- **API:** FastAPI con validación estricta (422 entrada inválida, 404 recurso inexistente, 503 artefacto ausente).\n"
        "- **Panel:** Streamlit; cada página consume la API.\n"
        "- **Calidad:** cientos de pruebas unitarias, HTTP y de páginas; despliegue con Docker.")

st.subheader(":material/menu_book: Glosario en una línea")
st.caption("Pasa por aquí si un término de las páginas no te suena.")
glossary()

page_pager("como_funciona")
