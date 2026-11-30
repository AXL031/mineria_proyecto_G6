"""Capa visual «Material AI» del panel (portada del DESIGN.md de FoodSave a Streamlit).

Tokens, superficies, botones, campos, tarjetas, tablas, avisos, barra del ciclo,
cabecera de página, paginador, tarjeta de veredicto, glosario y movimiento.
Todo es CSS con propiedades personalizadas; ``ux.py`` genera el HTML que lo usa.
Los selectores ``data-testid`` apuntan a la estructura de Streamlit 1.5x/1.6x.
"""

LIGHT_TOKENS = """
  --ma-azul: #4285F4; --ma-azul-oscuro: #1A73E8; --ma-rojo: #EA4335; --ma-amarillo: #FBBC05;
  --ma-verde: #34A853; --ma-cian: #00BCD4; --ma-gris: #5F6368;
  --ma-degradado: linear-gradient(90deg, #4285F4 0%, #34A853 100%);
  --ma-degradado-ia: linear-gradient(90deg, #4285F4, #00BCD4, #34A853, #FBBC05, #EA4335);
  --ma-sombra-1: 0 1px 2px rgba(60,64,67,.12), 0 1px 3px 1px rgba(60,64,67,.06);
  --ma-sombra-2: 0 2px 12px rgba(60,64,67,.10);
  --ma-sombra-3: 0 6px 24px rgba(60,64,67,.16);
  --ma-radio: 8px; --ma-radio-md: 16px; --ma-radio-lg: 24px;
  --ma-curva: cubic-bezier(.2, 0, 0, 1);
  --color-primario: #1A73E8; --color-primario-oscuro: #1558B0; --color-primario-suave: #E8F0FE;
  --color-primario-tenue: #F3F7FE; --color-primario-borde: #AECBFA; --color-sobre-primario: #FFFFFF;
  --color-texto: #202124; --color-texto-medio: #3C4043; --color-texto-secundario: #5F6368;
  --color-fondo: #F8F9FA; --color-superficie: #FFFFFF; --color-superficie-2: #F1F3F4;
  --color-borde: #E3E6EA; --color-borde-campo: #BDC1C6; --color-neutro-suave: #F1F3F4;
  --color-exito: #137333; --color-exito-suave: #E6F4EA; --color-exito-borde: #A8DAB5;
  --color-advertencia: #A15C00; --color-advertencia-suave: #FEF7E0; --color-advertencia-borde: #FDE293;
  --color-error: #C5221F; --color-error-suave: #FCE8E6; --color-error-borde: #F6AEA9;
  --color-info: #1967D2; --color-info-suave: #E8F0FE;
"""

DARK_TOKENS = """
  --color-primario: #8AB4F8; --color-primario-oscuro: #AECBFA; --color-primario-suave: #1F3760;
  --color-primario-tenue: #19253A; --color-primario-borde: #2F4F80; --color-sobre-primario: #0B1F3F;
  --color-texto: #E8EAED; --color-texto-medio: #C4C7C5; --color-texto-secundario: #9AA0A6;
  --color-fondo: #131314; --color-superficie: #1E1F20; --color-superficie-2: #282A2C;
  --color-borde: #3C4043; --color-borde-campo: #5F6368; --color-neutro-suave: #2D2F31;
  --color-exito: #81C995; --color-exito-suave: #1E3A2A; --color-exito-borde: #2F5E3F;
  --color-advertencia: #FDD663; --color-advertencia-suave: #3A3014; --color-advertencia-borde: #5C4B12;
  --color-error: #F28B82; --color-error-suave: #3C1F1D; --color-error-borde: #6A2D29;
  --color-info: #8AB4F8; --color-info-suave: #1F3760;
  --ma-sombra-1: 0 1px 3px rgba(0,0,0,.5); --ma-sombra-2: 0 2px 12px rgba(0,0,0,.45); --ma-sombra-3: 0 6px 24px rgba(0,0,0,.55);
"""

COMPONENTS = """
/* ===================== Material AI · base ===================== */
html, body, [data-testid='stAppViewContainer'] { background: var(--color-fondo); color: var(--color-texto); }
[data-testid='stAppViewContainer'] { -webkit-font-smoothing: antialiased; }
[data-testid='stMain'] .block-container, [data-testid='stMainBlockContainer'] { max-width: 1450px; padding: 24px 28px 56px; }
[data-testid='stMetricValue'], .ma-num { font-variant-numeric: tabular-nums; }
:focus-visible { outline: 2px solid var(--ma-azul) !important; outline-offset: 2px; border-radius: 4px; }
p, li { max-width: 80ch; }

/* Topbar translúcida con desenfoque */
[data-testid='stHeader'] {
  background: color-mix(in srgb, var(--color-fondo) 86%, transparent) !important;
  backdrop-filter: saturate(1.4) blur(12px); -webkit-backdrop-filter: saturate(1.4) blur(12px);
}

/* ===================== Menú lateral por etapas ===================== */
[data-testid='stSidebar'] { background: var(--color-superficie); border-right: 1px solid var(--color-borde); }
[data-testid='stSidebarNav'], [data-testid='stSidebarNavItems'] { counter-reset: etapa 1; }
[data-testid='stNavSectionHeader'] { display: flex; align-items: center; gap: 8px; }
[data-testid='stNavSectionHeader']::before {
  counter-increment: etapa; content: counter(etapa); flex: none; width: 22px; height: 22px; border-radius: 50%;
  display: inline-grid; place-items: center; font-size: .7rem; font-weight: 700; color: #fff;
  background: var(--ma-degradado); letter-spacing: 0; font-variant-numeric: tabular-nums;
}
[data-testid='stSidebarNavLink'] {
  min-height: 40px; border-radius: 999px !important; position: relative; overflow: hidden;
  transition: background-color .2s var(--ma-curva), transform .2s var(--ma-curva);
}
[data-testid='stSidebarNavLink']:hover { background: var(--color-primario-tenue) !important; transform: translateX(3px); }
[data-testid='stSidebarNavLink']:hover [data-testid='stIconMaterial'] { transform: scale(1.12); color: var(--color-primario); }
[data-testid='stSidebarNavLink'] [data-testid='stIconMaterial'] { transition: transform .2s var(--ma-curva), color .2s var(--ma-curva); }
[data-testid='stSidebarNavLink'][aria-current='page'] {
  background: var(--color-primario-suave) !important; box-shadow: inset 3px 0 0 var(--color-primario);
}
[data-testid='stSidebarNavLink'][aria-current='page'] span { color: var(--color-primario-oscuro) !important; font-weight: 600; }

/* ===================== Botones ===================== */
.stButton button, .stFormSubmitButton button, .stDownloadButton button, [data-testid='stPageLink-NavLink'] {
  min-height: 40px; border-radius: var(--ma-radio) !important; font-size: .875rem; font-weight: 600; letter-spacing: .01em;
  position: relative; overflow: hidden;
  transition: background-color .2s var(--ma-curva), box-shadow .2s var(--ma-curva), transform .1s var(--ma-curva), border-color .2s var(--ma-curva);
}
.stButton button[kind='secondary'], .stDownloadButton button {
  background: transparent; border: 1.5px solid var(--color-borde-campo) !important; color: var(--color-primario) !important;
}
.stButton button[kind='secondary']:hover, .stDownloadButton button:hover {
  background: var(--color-primario-tenue); border-color: var(--color-primario-borde) !important; transform: translateY(-1px);
}
button[kind='primary'], button[kind='primaryFormSubmit'] {
  background: var(--color-primario) !important; border: 1px solid var(--color-primario) !important; color: var(--color-sobre-primario) !important;
}
button[kind='primary']:hover, button[kind='primaryFormSubmit']:hover {
  background: color-mix(in srgb, var(--color-primario) 92%, #000) !important; transform: translateY(-1px);
  box-shadow: 0 4px 12px color-mix(in srgb, var(--color-primario) 35%, transparent);
}
.stButton button:active, .stFormSubmitButton button:active { transform: translateY(1px); }
[data-testid='stPageLink-NavLink'] { border: 1px solid var(--color-borde); background: var(--color-superficie); padding: 8px 14px; }
[data-testid='stPageLink-NavLink']:hover { background: var(--color-primario-tenue); border-color: var(--color-primario-borde); transform: translateY(-1px); }
.ma-ripple { position: absolute; border-radius: 50%; background: currentColor; opacity: .18; transform: scale(0);
  pointer-events: none; animation: ma-ripple .55s var(--ma-curva) forwards; }

/* ===================== Campos ===================== */
[data-baseweb='input'], [data-baseweb='select'] > div, [data-baseweb='textarea'] {
  background: var(--color-superficie) !important; border-color: var(--color-borde-campo) !important; border-radius: var(--ma-radio) !important;
  transition: border-color .2s var(--ma-curva), box-shadow .2s var(--ma-curva);
}
[data-baseweb='input']:hover, [data-baseweb='select'] > div:hover { border-color: var(--color-texto-secundario) !important; }
[data-baseweb='input']:focus-within, [data-baseweb='select'] > div:focus-within, [data-baseweb='textarea']:focus-within {
  border-color: var(--ma-azul) !important; box-shadow: 0 0 0 4px color-mix(in srgb, var(--ma-azul) 18%, transparent) !important;
}
[aria-invalid='true'] { border-color: var(--ma-rojo) !important; animation: ma-shake .4s; }
[data-testid='stWidgetLabel'] p { font-size: .875rem; font-weight: 500; color: var(--color-texto-medio); }
input[type='checkbox'], input[type='radio'] { accent-color: var(--color-primario); }

/* ===================== Tarjetas, KPIs y formularios ===================== */
[data-testid='stMetric'], [data-testid='stForm'], [data-testid='stExpander'] details,
[data-testid='stVerticalBlockBorderWrapper'] {
  background: var(--color-superficie); border: 1px solid var(--color-borde) !important; border-radius: var(--ma-radio-md) !important;
  box-shadow: var(--ma-sombra-1);
  transition: box-shadow .25s var(--ma-curva), transform .25s var(--ma-curva), border-color .25s var(--ma-curva);
}
[data-testid='stVerticalBlockBorderWrapper']:hover, [data-testid='stForm']:hover {
  box-shadow: var(--ma-sombra-2); border-color: color-mix(in srgb, var(--color-primario) 18%, var(--color-borde)) !important;
}
[data-testid='stMetric'] { padding: 18px 20px; border-top: 1px solid var(--color-borde) !important; }
[data-testid='stMetric']:hover { transform: translateY(-3px); box-shadow: var(--ma-sombra-2); }
[data-testid='stMetricValue'] { font-size: 1.65rem !important; font-weight: 700; letter-spacing: -.02em; color: var(--color-primario); }
[data-testid='stMetricLabel'] p { font-size: .75rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--color-texto-secundario); }
/* KPI destacado: la primera tarjeta de cada fila */
[data-testid='stHorizontalBlock'] > [data-testid='stColumn']:first-child > div > div > [data-testid='stElementContainer'] > [data-testid='stMetric'],
[data-testid='stHorizontalBlock'] > [data-testid='stColumn']:first-child [data-testid='stMetric'] {
  background: linear-gradient(135deg, #1A73E8, #174EA6); border-color: transparent !important;
}
[data-testid='stHorizontalBlock'] > [data-testid='stColumn']:first-child [data-testid='stMetric'] [data-testid='stMetricValue'] { color: #FFFFFF; }
[data-testid='stHorizontalBlock'] > [data-testid='stColumn']:first-child [data-testid='stMetric'] [data-testid='stMetricLabel'] p { color: #D2E3FC; }
[data-testid='stForm'] { padding: 24px !important; }

/* ===================== Tablas ===================== */
[data-testid='stDataFrame'], [data-testid='stTable'] { border-radius: var(--ma-radio-md); box-shadow: var(--ma-sombra-1); overflow: hidden; border: 1px solid var(--color-borde); }

/* ===================== Avisos como paneles de estado ===================== */
[data-testid='stAlertContainer'] {
  border-radius: var(--ma-radio) !important; border: 1px solid var(--color-borde) !important; border-left: 4px solid var(--color-info) !important;
  background: var(--color-info-suave) !important; color: var(--color-texto) !important; box-shadow: none;
  animation: ma-entrada .35s var(--ma-curva) both;
}
[data-testid='stAlertContainer']:has([data-testid='stAlertContentSuccess']) { border-left-color: var(--color-exito) !important; background: var(--color-exito-suave) !important; }
[data-testid='stAlertContainer']:has([data-testid='stAlertContentWarning']) { border-left-color: var(--ma-amarillo) !important; background: var(--color-advertencia-suave) !important; }
[data-testid='stAlertContainer']:has([data-testid='stAlertContentError']) {
  border-left-color: var(--color-error) !important; background: var(--color-error-suave) !important;
  animation: ma-entrada .35s var(--ma-curva) both, ma-pulso 1.6s .4s var(--ma-curva) 2;
}
[data-testid='stToast'] { border-radius: 12px !important; box-shadow: var(--ma-sombra-3) !important; border-left: 5px solid var(--ma-azul); animation: ma-toast-in .32s var(--ma-curva) both; }

/* ===================== Pestañas y expanders ===================== */
[role='tablist'] { gap: 6px; border-bottom: 1px solid var(--color-borde); }
[role='tab'] { border-radius: 999px 999px 0 0; padding: 8px 16px; font-weight: 600; }
[role='tab'][aria-selected='true'] { color: var(--color-primario) !important; background: var(--color-primario-tenue); }
[data-testid='stExpander'] details summary:hover { color: var(--color-primario); }

/* ===================== Carga: esqueleto en lugar de spinner ===================== */
[data-testid='stSpinner'] > div { display: flex; flex-direction: column; gap: 6px; }
[data-testid='stSpinner']::after {
  content: ''; display: block; width: 100%; max-width: 420px; height: 14px; border-radius: 6px; margin-top: 4px;
  background: linear-gradient(90deg, var(--color-neutro-suave) 25%, color-mix(in srgb, var(--color-superficie) 70%, transparent) 50%, var(--color-neutro-suave) 75%);
  background-size: 200% 100%; animation: ma-ia-flow 1.4s linear infinite;
}

/* ===================== Barra del ciclo (6 etapas) ===================== */
.ma-cycle { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 8px; margin: 0 0 18px; padding: 0; list-style: none; }
.ma-cycle a { text-decoration: none !important; color: inherit !important; }
.ma-cycle-step {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: var(--ma-radio);
  border: 1px solid var(--color-borde); background: var(--color-superficie); position: relative;
  transition: border-color .2s var(--ma-curva), transform .2s var(--ma-curva), box-shadow .2s var(--ma-curva);
  animation: ma-entrada .42s var(--ma-curva) both;
}
.ma-cycle-step:hover { border-color: var(--etapa); transform: translateY(-1px); box-shadow: var(--ma-sombra-1); }
.ma-cycle-step.is-current { background: color-mix(in srgb, var(--etapa) 8%, var(--color-superficie)); border-color: color-mix(in srgb, var(--etapa) 45%, var(--color-borde)); }
.ma-cycle-step.is-current::after { content: ''; position: absolute; left: 12px; right: 12px; bottom: -1px; height: 3px; border-radius: 3px; background: var(--etapa); }
.ma-stage-number {
  flex: none; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center;
  font-size: .75rem; font-weight: 700; color: #fff; background: var(--etapa); font-variant-numeric: tabular-nums;
  transition: transform .2s var(--ma-curva);
}
.ma-cycle-step:hover .ma-stage-number { transform: scale(1.15); }
.ma-cycle-step.is-current .ma-stage-number { animation: ma-latido 2.4s ease-in-out infinite; }
.ma-cycle-step.is-later .ma-stage-number { background: var(--color-texto-secundario); }
.ma-cycle-step[style*='--ma-amarillo'] .ma-stage-number { color: #3C4043; }
.ma-cycle-text { display: flex; flex-direction: column; min-width: 0; }
.ma-cycle-text b { font-size: .8rem; font-weight: 600; color: var(--color-texto); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ma-cycle-text small { font-size: .7rem; color: var(--color-texto-secundario); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ma-cycle-step:nth-child(2) { animation-delay: 80ms; } .ma-cycle-step:nth-child(3) { animation-delay: 160ms; }
.ma-cycle-step:nth-child(4) { animation-delay: 240ms; } .ma-cycle-step:nth-child(5) { animation-delay: 320ms; }
.ma-cycle-step:nth-child(6) { animation-delay: 400ms; }

/* ===================== Cabecera de página ===================== */
.ma-page-header {
  display: grid; grid-template-columns: 48px minmax(0, 1fr) auto; gap: 16px; align-items: start;
  padding: 22px 24px; margin: 0 0 14px; border-radius: var(--ma-radio-md); background: var(--color-superficie);
  border: 1px solid var(--color-borde); box-shadow: var(--ma-sombra-1); position: relative; overflow: hidden;
  animation: ma-entrada .42s var(--ma-curva) both;
}
.ma-page-header::before { content: ''; position: absolute; left: 0; right: 0; top: 0; height: 4px; background: var(--ma-degradado-ia); background-size: 200% 100%; animation: ma-ia-flow 6s linear infinite; }
.ma-page-icon {
  width: 48px; height: 48px; border-radius: 14px; display: grid; place-items: center;
  background: color-mix(in srgb, var(--etapa) 14%, var(--color-superficie)); color: color-mix(in srgb, var(--etapa) 75%, var(--color-texto));
  transition: transform .25s var(--ma-curva);
}
.ma-page-header:hover .ma-page-icon { transform: rotate(-6deg) scale(1.06); }
.ma-eyebrow { font-size: .72rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: color-mix(in srgb, var(--etapa) 75%, var(--color-texto)); }
.ma-page-header h1.ma-title { font-size: clamp(1.5rem, 2vw, 2rem) !important; font-weight: 700; line-height: 1.2; letter-spacing: -.01em; margin: 2px 0 6px; padding: 0; color: var(--color-texto); }
.ma-page-header p { margin: 0; color: var(--color-texto-secundario); max-width: 72ch; font-size: .95rem; }
.ma-purpose { margin-top: 10px !important; display: inline-flex; gap: 8px; align-items: center; font-size: .85rem !important;
  padding: 6px 12px; border-radius: 999px; background: var(--color-primario-tenue); color: var(--color-primario-oscuro) !important; }
.ma-next-hint {
  align-self: center; max-width: 260px; display: flex; flex-direction: column; gap: 2px; padding: 10px 14px; border-radius: var(--ma-radio);
  border: 1px dashed var(--color-primario-borde); text-decoration: none !important; color: var(--color-texto) !important;
  transition: background-color .2s var(--ma-curva), transform .2s var(--ma-curva);
}
.ma-next-hint small { font-size: .7rem; font-weight: 600; letter-spacing: .05em; text-transform: uppercase; color: var(--color-texto-secundario); }
.ma-next-hint b { font-size: .9rem; color: var(--color-primario); display: inline-flex; gap: 6px; align-items: center; }
.ma-next-hint:hover { background: var(--color-primario-tenue); transform: translateY(-1px); }
.ma-next-hint:hover .ma-arrow { transform: translateX(4px); }
.ma-arrow { display: inline-block; transition: transform .2s var(--ma-curva); }

/* ===================== Paginador ===================== */
.ma-pager-title { margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--color-borde); font-size: .72rem; font-weight: 600;
  letter-spacing: .06em; text-transform: uppercase; color: var(--color-texto-secundario); }

/* ===================== Veredicto (resultado en lenguaje claro) ===================== */
.ma-verdict {
  --tono: var(--color-info); --tono-suave: var(--color-info-suave);
  display: grid; grid-template-columns: 56px minmax(0, 1fr); gap: 16px; padding: 20px 22px; margin: 6px 0 16px;
  border-radius: var(--ma-radio-md); background: var(--color-superficie); border: 1px solid var(--color-borde);
  border-left: 5px solid var(--tono); box-shadow: var(--ma-sombra-2); animation: ma-entrada .42s var(--ma-curva) both;
}
.ma-verdict[data-level='alto'] { --tono: var(--color-error); --tono-suave: var(--color-error-suave); }
.ma-verdict[data-level='medio'] { --tono: var(--color-advertencia); --tono-suave: var(--color-advertencia-suave); }
.ma-verdict[data-level='bajo'] { --tono: var(--color-exito); --tono-suave: var(--color-exito-suave); }
.ma-verdict-icon { width: 56px; height: 56px; border-radius: 50%; display: grid; place-items: center; background: var(--tono-suave); color: var(--tono); }
.ma-verdict[data-level='alto'] .ma-verdict-icon { animation: ma-shake .45s .15s; }
.ma-verdict[data-level='bajo'] .ma-verdict-icon { animation: ma-pop .4s .1s both; }
.ma-verdict h3 { margin: 0 0 4px; padding: 0; font-size: 1.2rem; font-weight: 700; color: var(--tono); }
.ma-verdict p { margin: 0 0 10px; color: var(--color-texto-medio); }
.ma-meter { position: relative; height: 12px; border-radius: 999px; background: linear-gradient(90deg, var(--color-exito-suave), var(--color-advertencia-suave), var(--color-error-suave)); border: 1px solid var(--color-borde); margin: 22px 0 6px; }
.ma-meter-fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; background: var(--tono); transform-origin: left; animation: ma-crecer .9s var(--ma-curva) both; }
.ma-meter-mark { position: absolute; top: -8px; bottom: -8px; width: 2px; background: var(--color-texto); }
.ma-meter-mark span { position: absolute; top: -20px; left: 50%; transform: translateX(-50%); font-size: .7rem; font-weight: 600; white-space: nowrap; color: var(--color-texto-secundario); }
.ma-meter-scale { display: flex; justify-content: space-between; font-size: .72rem; color: var(--color-texto-secundario); }
.ma-verdict ul { margin: 8px 0 0; padding-left: 18px; color: var(--color-texto-medio); font-size: .9rem; }

/* ===================== Panel de estado con «qué hacer» ===================== */
.ma-state { padding: 16px 18px; border-radius: var(--ma-radio); background: var(--color-superficie-2); border-left: 4px solid var(--color-info); margin: 8px 0 14px; animation: ma-entrada .35s var(--ma-curva) both; }
.ma-state[data-kind='alerta'] { border-left-color: var(--color-error); animation: ma-entrada .35s var(--ma-curva) both, ma-pulso 1.6s .4s var(--ma-curva) 2; }
.ma-state[data-kind='ok'] { border-left-color: var(--color-exito); }
.ma-state b { display: block; margin-bottom: 6px; }
.ma-state ol { margin: 6px 0 0; padding-left: 20px; font-size: .9rem; color: var(--color-texto-medio); }
.ma-state code { background: var(--color-superficie); padding: 1px 6px; border-radius: 4px; }

/* ===================== Glosario ===================== */
.ma-term { border-bottom: 1.5px dotted var(--color-primario); cursor: help; position: relative; }
.ma-glossary { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }
.ma-glossary div { padding: 12px 14px; border-radius: var(--ma-radio); background: var(--color-superficie); border: 1px solid var(--color-borde);
  transition: transform .2s var(--ma-curva), box-shadow .2s var(--ma-curva); }
.ma-glossary div:hover { transform: translateY(-2px); box-shadow: var(--ma-sombra-2); }
.ma-glossary b { color: var(--color-primario); display: block; margin-bottom: 2px; }
.ma-glossary span { font-size: .875rem; color: var(--color-texto-medio); }

/* Revelar al hacer scroll (lo activa el script de ux.enhance) */
.ma-js [data-revelar] { opacity: 0; transform: translateY(24px); transition: opacity .6s var(--ma-curva), transform .6s var(--ma-curva); }
.ma-js [data-revelar].is-visible { opacity: 1; transform: none; }
[data-testid='stElementContainer']:has(iframe[srcdoc*='ma-enhance']) { display: none; }

/* ===================== Keyframes ===================== */
@keyframes ma-entrada { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: none; } }
@keyframes ma-fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes ma-pop { 0% { transform: scale(.4); opacity: 0; } 70% { transform: scale(1.12); opacity: 1; } 100% { transform: scale(1); } }
@keyframes ma-shake { 0%,100% { transform: none; } 20% { transform: translateX(-4px) rotate(-6deg); } 40% { transform: translateX(4px) rotate(6deg); } 60% { transform: translateX(-3px); } 80% { transform: translateX(2px); } }
@keyframes ma-ripple { to { transform: scale(1); opacity: 0; } }
@keyframes ma-pulso { 0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--ma-rojo) 30%, transparent); } 100% { box-shadow: 0 0 0 10px transparent; } }
@keyframes ma-latido { 0%,100% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--etapa) 45%, transparent); } 50% { box-shadow: 0 0 0 6px transparent; } }
@keyframes ma-ia-flow { from { background-position: 0 0; } to { background-position: -200% 0; } }
@keyframes ma-toast-in { from { opacity: 0; transform: translateX(110%) scale(.96); } to { opacity: 1; transform: none; } }
@keyframes ma-crecer { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* ===================== Responsivo ===================== */
@media (max-width: 1360px) { .ma-cycle-text small { display: none; } }
@media (max-width: 1100px) { .ma-cycle { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 767px) {
  .ma-cycle { grid-template-columns: repeat(6, 40px); overflow-x: auto; }
  .ma-cycle-text { display: none; } .ma-cycle-step.is-current .ma-cycle-text { display: flex; }
  .ma-page-header { grid-template-columns: 40px 1fr; } .ma-next-hint { grid-column: 1 / -1; max-width: none; }
  [data-testid='stMain'] .block-container { padding: 20px 16px 48px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; }
  .ma-js [data-revelar] { opacity: 1; transform: none; }
}
"""


def material_css(dark: bool = False) -> str:
    """Hoja Material AI; en oscuro sobrescribe los semánticos (las marcas no cambian)."""
    tokens = LIGHT_TOKENS + (DARK_TOKENS if dark else "")
    return ":root {" + tokens + "}\n" + COMPONENTS
