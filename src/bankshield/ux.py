"""Componentes de experiencia de usuario «a prueba de errores» para el panel.

- ``PAGES`` y ``STAGES``: el recorrido del panel en seis etapas con su color.
- ``page_intro``: barra del ciclo + cabecera con propósito y «siguiente paso» + guía.
- ``page_pager``: anterior / siguiente al pie de cada página.
- ``verdict``: resultado en lenguaje claro con medidor y umbral.
- ``state_panel`` y ``problem``: estados con instrucciones concretas de qué hacer.
- ``glossary`` y ``term``: vocabulario técnico explicado en una línea.
- ``enhance``: onda Material en botones y revelado al hacer scroll (JS en el documento del panel).
"""

from __future__ import annotations

from html import escape

import streamlit as st
import streamlit.components.v1 as components

from bankshield.ui import icon, nav_link, page_guide

STAGES = [
    {"n": 1, "title": "Empezar", "hint": "Qué es y cómo funciona", "color": "var(--ma-azul)", "first": "inicio"},
    {"n": 2, "title": "Riesgo y fraude", "hint": "Evaluar operaciones y solicitudes", "color": "var(--ma-rojo)", "first": "fraude"},
    {"n": 3, "title": "Transacciones", "hint": "Redes, pronósticos y segmentos", "color": "var(--ma-cian)", "first": "redes"},
    {"n": 4, "title": "Texto", "hint": "Reclamos y opiniones", "color": "var(--ma-amarillo)", "first": "reclamos"},
    {"n": 5, "title": "Patrones", "hint": "Asociaciones, valor y comunidades", "color": "var(--ma-verde)", "first": "asociaciones"},
    {"n": 6, "title": "Gobierno", "hint": "Modelos, explicaciones y monitoreo", "color": "var(--ma-azul-oscuro)", "first": "modelos"},
]

# Orden del recorrido: clave, archivo, ruta, título, icono, etapa, propósito en lenguaje claro.
PAGES = [
    ("inicio", "inicio.py", "", "Inicio", "home", 1, "Ver todos los módulos y elegir por dónde empezar."),
    ("como_funciona", "pages/00_como_funciona.py", "como-funciona", "Cómo funciona", "sparkles", 1,
     "Entender en dos minutos cómo viajan los datos y qué hace cada módulo."),
    ("fraude", "pages/01_fraude.py", "fraude", "Detección de fraude", "shield", 2,
     "Saber si una operación parece fraude según el modelo, y por qué."),
    ("credito", "pages/02_credito.py", "credito", "Riesgo crediticio", "credit-card", 2,
     "Estimar la probabilidad de que una solicitud de préstamo no se pague."),
    ("regresion", "pages/07_regresion.py", "regresion", "Regresión del monto", "line-chart", 2,
     "Estimar cuánto dinero mueve una operación según su tipo y saldo."),
    ("redes", "pages/03_redes.py", "redes", "Redes de transacciones", "network", 3,
     "Ver quién envía dinero a quién y detectar cuentas que concentran movimientos."),
    ("pronosticos", "pages/04_pronosticos.py", "pronosticos", "Pronósticos", "trending-up", 3,
     "Anticipar cuántas operaciones y cuánto monto habrá en las próximas horas."),
    ("segmentos", "pages/06_segmentos.py", "segmentos", "Segmentos de cuentas", "layers", 3,
     "Agrupar cuentas parecidas para tratarlas de forma distinta."),
    ("reclamos", "pages/05_reclamos.py", "reclamos", "Reclamos y NLP", "message", 4,
     "Clasificar automáticamente un reclamo escrito por un cliente."),
    ("topicos", "pages/11_topicos.py", "topicos", "Tópicos y opiniones", "message", 4,
     "Descubrir de qué se quejan los clientes y con qué palabras."),
    ("asociaciones", "pages/08_asociaciones.py", "asociaciones", "Reglas de asociación", "network", 5,
     "Encontrar condiciones que suelen aparecer juntas en las operaciones."),
    ("valor", "pages/09_valor_clientes.py", "valor", "Valor y clustering", "layers", 5,
     "Saber qué cuentas aportan más valor y cuáles están en riesgo de irse."),
    ("comunidades", "pages/10_comunidades.py", "comunidades", "Comunidades", "network", 5,
     "Ver qué productos, problemas y empresas están conectados entre sí."),
    ("modelos", "pages/12_modelos.py", "modelos", "Modelos y preparación", "database", 6,
     "Ver cómo se limpiaron los datos y qué modelo funcionó mejor."),
    ("explicabilidad", "pages/13_explicabilidad.py", "explicabilidad", "Explicabilidad", "sparkles", 6,
     "Entender por qué el modelo dio un resultado para un caso concreto."),
    ("monitoreo", "pages/14_monitoreo.py", "monitoreo", "Monitoreo y auditoría", "trending-up", 6,
     "Vigilar si los datos cambian y si conviene reentrenar los modelos."),
]
_BY_KEY = {page[0]: page for page in PAGES}

GLOSSARY = {
    "Score": "Número entre 0 y 1 que da el modelo: cuanto más alto, más se parece a los casos de fraude que vio.",
    "Umbral": "Valor de corte elegido con datos históricos: si el score lo iguala o supera, se genera una alerta.",
    "Probabilidad calibrada": "Probabilidad ajustada para que «30 %» signifique que ~30 de cada 100 casos parecidos fallan.",
    "Soporte": "Qué fracción de todas las operaciones cumple la regla.",
    "Confianza": "De las operaciones que cumplen la condición, qué fracción también cumple el resultado.",
    "Lift": "Cuántas veces más probable es el resultado cuando se cumple la condición. 1 = sin relación.",
    "RFM": "Recencia (hace cuánto), Frecuencia (cuántas veces) y Monto (cuánto dinero) de cada cuenta.",
    "CLV": "Valor estimado que una cuenta aportará en el horizonte elegido.",
    "Silueta": "Qué tan separados están los grupos de un clustering (−1 a 1; más alto es mejor).",
    "Modularidad": "Qué tan marcadas son las comunidades de una red (0 a 1; más alto es más marcado).",
    "SHAP": "Reparte la predicción entre las variables: cuánto sube o baja el resultado cada una.",
    "LIME": "Aproxima el modelo alrededor de un caso con uno simple para ver qué variables influyen.",
    "PSI": "Mide cuánto cambió la distribución de una variable: < 0,10 estable, ≥ 0,25 cambio fuerte.",
    "MAE": "Error absoluto medio: cuánto se equivoca el modelo en promedio, en las unidades del dato.",
    "ROC-AUC": "Capacidad de ordenar casos positivos sobre negativos (0,5 azar; 1 perfecto).",
    "Backtesting": "Probar el pronóstico en el pasado, como si no se conociera lo que vino después.",
}


def _stage(number):
    return STAGES[number - 1]


def _href(route):
    return f"./{route}" if route else "./"


def cycle_bar(current_stage: int) -> str:
    steps = []
    for stage in STAGES:
        state = "is-current" if stage["n"] == current_stage else ("is-later" if stage["n"] > current_stage else "is-done")
        route = _BY_KEY[stage["first"]][2]
        steps.append(
            f'<li class="ma-cycle-step {state}" style="--etapa:{stage["color"]}">'
            f'<a href="{_href(route)}" target="_self" style="display:contents" aria-label="Ir a {escape(stage["title"])}">'
            f'<span class="ma-stage-number">{stage["n"]}</span>'
            f'<span class="ma-cycle-text"><b>{escape(stage["title"])}</b><small>{escape(stage["hint"])}</small></span></a></li>')
    return f'<ol class="ma-cycle" aria-label="Recorrido del panel">{"".join(steps)}</ol>'


def stage_bar(key: str) -> None:
    """Solo la barra del ciclo (para páginas con cabecera propia tipo héroe)."""
    st.markdown(cycle_bar(_BY_KEY[key][5]), unsafe_allow_html=True)


def _neighbors(key):
    keys = [page[0] for page in PAGES]
    index = keys.index(key)
    previous = PAGES[index - 1] if index > 0 else None
    following = PAGES[index + 1] if index + 1 < len(PAGES) else None
    return previous, following


def page_intro(key: str, *, header: bool = True, guide: bool = True, guide_open: bool = False) -> None:
    """Barra del ciclo, cabecera con propósito y siguiente paso, y guía de uso."""
    _, _, _, title, icon_name, stage_number, purpose = _BY_KEY[key]
    stage = _stage(stage_number)
    st.markdown(cycle_bar(stage_number), unsafe_allow_html=True)
    if header:
        _, following = _neighbors(key)
        next_html = ""
        if following:
            next_html = (f'<a class="ma-next-hint" href="{_href(following[2])}" target="_self">'
                         f'<small>Siguiente paso</small><b>{escape(following[3])} <span class="ma-arrow">→</span></b></a>')
        st.markdown(
            f'<header class="ma-page-header" style="--etapa:{stage["color"]}">'
            f'<div class="ma-page-icon">{icon(icon_name, 24)}</div>'
            f'<div><span class="ma-eyebrow">Etapa {stage["n"]} · {escape(stage["title"])}</span>'
            f'<h1 class="ma-title">{escape(title)}</h1>'
            f'<p class="ma-purpose">{icon("info", 16)}Para qué sirve: {escape(purpose)}</p></div>'
            f"{next_html}</header>",
            unsafe_allow_html=True)
    if guide:
        page_guide(key, open_=guide_open)


def page_pager(key: str) -> None:
    """Anterior / siguiente al pie, para recorrer el panel sin usar el menú."""
    previous, following = _neighbors(key)
    st.markdown('<div class="ma-pager-title">Continuar el recorrido</div>', unsafe_allow_html=True)
    left, _, right = st.columns([2, 3, 2])
    if previous:
        with left:
            nav_link(previous[1], f"← {previous[3]}", f":material/arrow_back:")
    if following:
        with right:
            nav_link(following[1], f"{following[3]} →", f":material/arrow_forward:")


def verdict(level: str, title: str, message: str, *, value: float | None = None, threshold: float | None = None,
            scale: tuple[str, str] = ("0", "1"), bullets: list[str] | None = None, value_label: str = "") -> None:
    """Resultado en lenguaje claro: nivel (alto, medio, bajo, info), medidor opcional y puntos clave."""
    icons = {"alto": "alert", "medio": "alert", "bajo": "check", "info": "info"}
    meter = ""
    if value is not None:
        fill = max(0.0, min(1.0, value)) * 100
        mark = ""
        if threshold is not None:
            mark = (f'<div class="ma-meter-mark" style="left:{max(0.0, min(1.0, threshold)) * 100:.1f}%">'
                    f"<span>Umbral</span></div>")
        meter = (f'<div class="ma-meter" role="img" aria-label="{escape(value_label or title)}">'
                 f'<div class="ma-meter-fill" style="width:{fill:.1f}%"></div>{mark}</div>'
                 f'<div class="ma-meter-scale"><span>{escape(scale[0])}</span><span>{escape(scale[1])}</span></div>')
    points = "".join(f"<li>{escape(item)}</li>" for item in (bullets or []))
    st.markdown(
        f'<section class="ma-verdict" data-level="{escape(level)}" role="status" aria-live="polite">'
        f'<div class="ma-verdict-icon">{icon(icons.get(level, "info"), 26)}</div>'
        f'<div><h3>{escape(title)}</h3><p>{escape(message)}</p>{meter}'
        f'{"<ul>" + points + "</ul>" if points else ""}</div></section>',
        unsafe_allow_html=True)


def state_panel(kind: str, title: str, steps: list[str] | None = None, detail: str = "") -> None:
    """Panel de estado (info, ok, alerta) con pasos numerados de qué hacer."""
    items = "".join(f"<li>{step}</li>" for step in (steps or []))
    st.markdown(f'<div class="ma-state" data-kind="{escape(kind)}" role="status"><b>{escape(title)}</b>'
                f'{escape(detail)}{"<ol>" + items + "</ol>" if items else ""}</div>', unsafe_allow_html=True)


PROBLEMS = {
    "offline": ("La API no responde", [
        "Abre una terminal en la carpeta del proyecto.",
        "Ejecuta <code>powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1</code> (o <code>docker compose up</code>).",
        "Espera el mensaje «Demo iniciada» y recarga esta página."]),
    "missing": ("Faltan datos o modelos para esta sección", [
        "Ejecuta <code>.venv-pruebas/Scripts/python.exe scripts/prepare_demo.py --scope full</code>.",
        "Para los reportes de cierre: <code>.venv-pruebas/Scripts/python.exe scripts/build_insights.py</code>.",
        "Reinicia la demo y vuelve a abrir la página."]),
    "invalid": ("Revisa los datos ingresados", [
        "Usa solo números positivos en montos y saldos.",
        "Comprueba que la antigüedad laboral no supere la edad menos 14 años.",
        "Si dudas, pulsa uno de los botones de ejemplo para rellenar el formulario."]),
}


def problem(kind: str) -> None:
    """Explica un error con pasos concretos (complementa al ``st.error`` corto de cada página)."""
    title, steps = PROBLEMS[kind]
    state_panel("alerta" if kind == "offline" else "info", f"Qué hacer: {title.lower()}", steps)


def term(word: str, label: str | None = None) -> str:
    """Término con definición al pasar el cursor (para usar dentro de st.markdown con HTML)."""
    return f'<span class="ma-term" title="{escape(GLOSSARY[word])}">{escape(label or word)}</span>'


def glossary(words: list[str] | None = None) -> None:
    items = "".join(f"<div><b>{escape(word)}</b><span>{escape(GLOSSARY[word])}</span></div>"
                    for word in (words or list(GLOSSARY)))
    st.markdown(f'<div class="ma-glossary">{items}</div>', unsafe_allow_html=True)


PARENT_JS = r"""
(function () {
  const doc = document;
  if (window.__maEnhanced) return;
  window.__maEnhanced = true;
  doc.documentElement.classList.add('ma-js');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const selector = "button, [data-testid='stSidebarNavLink'], [data-testid='stPageLink-NavLink'], .ma-next-hint, .ma-cycle-step";
  doc.addEventListener('pointerdown', function (event) {
    if (reduce) return;
    const target = event.target.closest && event.target.closest(selector);
    if (!target || target.disabled) return;
    const box = target.getBoundingClientRect();
    const size = Math.max(box.width, box.height) * 2;
    const ink = doc.createElement('span');
    ink.className = 'ma-ripple';
    ink.style.width = ink.style.height = size + 'px';
    ink.style.left = (event.clientX - box.left - size / 2) + 'px';
    ink.style.top = (event.clientY - box.top - size / 2) + 'px';
    if (getComputedStyle(target).position === 'static') target.style.position = 'relative';
    target.style.overflow = 'hidden';
    target.appendChild(ink);
    ink.addEventListener('animationend', function () { ink.remove(); });
  });
  if (!('IntersectionObserver' in window.parent)) return;
  const observer = new window.IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); observer.unobserve(entry.target); }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
  const mark = function () {
    doc.querySelectorAll("[data-testid='stMainBlockContainer'] [data-testid='stVerticalBlockBorderWrapper'], [data-testid='stMainBlockContainer'] [data-testid='stDataFrame'], [data-testid='stMainBlockContainer'] [data-testid='stVegaLiteChart'], .ma-verdict, .ma-glossary")
      .forEach(function (el) {
        if (el.dataset.revelar !== undefined) return;
        const box = el.getBoundingClientRect();
        if (box.top < window.innerHeight) return;  // lo visible al cargar no se oculta
        el.setAttribute('data-revelar', ''); observer.observe(el);
      });
  };
  mark();
  new window.MutationObserver(function () { window.requestAnimationFrame(mark); })
    .observe(doc.body, { childList: true, subtree: true });
})();
"""

ENHANCE_JS = """
<script>
(function () {
  try {
    const doc = window.parent.document;
    if (window.parent.__maEnhanced || doc.getElementById('ma-enhance')) return;
    const script = doc.createElement('script');
    script.id = 'ma-enhance';
    script.textContent = __CODE__;
    doc.head.appendChild(script);
  } catch (error) { /* sin acceso al documento: el panel funciona igual, sin onda ni revelado */ }
})();
</script>
"""


def enhance() -> None:
    """Instala una vez la onda Material y el revelado al hacer scroll en el documento del panel."""
    import json
    components.html(ENHANCE_JS.replace("__CODE__", json.dumps(PARENT_JS)), height=0)
