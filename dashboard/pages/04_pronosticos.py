"""Pronóstico de volumen y monitoreo temporal mediante la API."""

import os

import altair as alt
import pandas as pd
import requests
import streamlit as st
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem


API_URL = os.environ.get("BANKSHIELD_API_URL", "http://127.0.0.1:8000").rstrip("/")
configure_page(page_title="Pronósticos | BankShield", page_icon="📈", layout="wide")
page_intro("pronosticos")
st.caption("Demostración académica sobre horas simuladas de PaySim.")


def call_api(endpoint: str, params: dict | None = None):
    try:
        response = requests.get(
            f"{API_URL}/api/forecast/{endpoint}",
            params=params,
            timeout=30,
        )
        if response.status_code == 503:
            if endpoint == "comparison":
                st.error("La comparación no está disponible. Reinicia la demo para preparar SARIMA.")
                problem("missing")
            else:
                st.error("El reporte de monitoreo no está disponible. Ejecuta monitor_forecast_shift.py.")
                problem("missing")
            return None
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        st.error("No se pudo consultar la API temporal. Comprueba que esté iniciada.")
        problem("offline")
        return None


def projection_chart(history, prediction, *, color, cutoff, x_domain, y_domain, y_title):
    x = alt.X("step:Q", title="Hora simulada", scale=alt.Scale(domain=x_domain, nice=False),
              axis=alt.Axis(format="d", tickMinStep=1))
    y = alt.Y("value:Q", title=y_title, scale=alt.Scale(domain=y_domain, nice=False),
              axis=alt.Axis(format="~s"))
    observed = alt.Chart(history).mark_line(color="#94a3b8").encode(
        x=x, y=y, tooltip=[alt.Tooltip("step:Q", title="Paso", format="d"),
                           alt.Tooltip("value:Q", title="Observado", format=",.2f")],
    )
    projected = alt.Chart(prediction).mark_line(color=color, strokeWidth=2.5, point=True).encode(
        x=x, y=y,
        strokeDash=alt.StrokeDash("segment:N", legend=None, scale=alt.Scale(
            domain=["Pronóstico histórico", "Proyección futura"], range=[[6, 4], [1, 0]],
        )),
        tooltip=[alt.Tooltip("step:Q", title="Paso", format="d"),
                 alt.Tooltip("segment:N", title="Tramo"),
                 alt.Tooltip("value:Q", title="Pronóstico", format=",.2f")],
    )
    boundary = alt.Chart(pd.DataFrame({"step": [cutoff + 0.5]})).mark_rule(
        color="#94a3b8", opacity=0.65, strokeDash=[2, 4],
    ).encode(x=x)
    return (boundary + observed + projected).properties(height=280)


left, middle, right = st.columns(3)
target_label = left.selectbox(
    "Objetivo",
    ["Cantidad de transacciones", "Monto total"],
)
target = (
    "transaction_count" if target_label == "Cantidad de transacciones" else "total_amount"
)
horizon = middle.slider("Horizonte (steps)", min_value=1, max_value=72, value=24)
history_steps = right.slider(
    "Historia visible (steps)", min_value=24, max_value=336, value=48, step=24
)

parameters = {"target": target, "horizon": horizon, "history_steps": history_steps}
generate = st.button("Generar proyección", type="primary")
if generate:
    st.session_state["forecast_comparison"] = call_api("comparison", {**parameters, "include_backtest": True})
    st.session_state["forecast_comparison_parameters"] = parameters

projection = st.session_state.get("forecast_comparison")
if projection is not None and not (isinstance(projection, dict) and projection.get("backtest")):
    st.session_state.pop("forecast_comparison", None)
    st.session_state.pop("forecast_comparison_parameters", None)
    projection = None
    if generate:
        st.error("La API devolvió una proyección sin evaluación histórica. Reinicia BankShield y vuelve a generarla.")
    else:
        st.info("La proyección guardada es de una versión anterior. Pulsa Generar proyección para actualizarla.")

if projection:
    if st.session_state.get("forecast_comparison_parameters") != parameters:
        st.warning(
            "La proyección mostrada corresponde a controles anteriores. "
            "Pulsa Generar proyección para actualizarla."
        )
    metrics = st.columns(3)
    value_format = ",.0f" if projection["target"] == "transaction_count" else ",.2f"
    metrics[0].metric(
        "Valor al corte operativo",
        format(projection["last_observed_value"], value_format),
    )
    metrics[1].metric("Corte operativo", projection["cutoff_step"])
    metrics[2].metric("Horizonte", f"{projection['horizon']} h")

    backtest = projection["backtest"]
    historical = pd.DataFrame(backtest["points"])
    history = pd.concat([
        pd.DataFrame(projection["history"]),
        historical[["step", "observed"]].rename(columns={"observed": "value"}),
    ]).drop_duplicates("step", keep="last").sort_values("step")
    forecast = pd.DataFrame(projection["forecast"])
    x_domain = [int(history["step"].iloc[0]), int(forecast["step"].iloc[-1])]
    y_domain = [0, max(
        1.0, float(history["value"].max()), float(forecast[["naive", "sarima"]].max().max()),
        float(historical[["naive", "sarima"]].max().max()),
    )]
    y_title = "Transacciones" if projection["target"] == "transaction_count" else "Monto simulado"
    st.caption(
        f"Gris para lo observado. Trazo discontinuo para la evaluación de los pasos "
        f"{backtest['start_step']}–{backtest['end_step']}, ajustada hasta el {backtest['cutoff_step']}. "
        "La línea sólida continúa con la proyección futura después del corte operativo."
    )
    for column, key, title, color in zip(
        st.columns(2), ("naive", "sarima"), ("Naive", projection["sarima_order"]),
        ("#3b82f6", "#14b8a6"),
    ):
        with column:
            st.subheader(title)
            st.caption(f"MAE de la evaluación histórica · {backtest['mae'][key]:,.2f}")
            prediction = pd.concat([
                historical[["step", key]].assign(segment="Pronóstico histórico"),
                forecast[["step", key]].assign(segment="Proyección futura"),
            ]).rename(columns={key: "value"})
            st.altair_chart(projection_chart(
                history, prediction, color=color, cutoff=projection["cutoff_step"],
                x_domain=x_domain, y_domain=y_domain, y_title=y_title,
            ))

st.divider()
st.subheader("Cambio histórico del tramo final")
if st.button("Consultar monitoreo"):
    st.session_state["forecast_monitoring"] = call_api("monitoring")

monitoring = st.session_state.get("forecast_monitoring")
if monitoring:
    status = monitoring["status"]
    if status == "change_detected":
        st.warning(
            f"Cambio detectado: {monitoring['alert_count']} indicadores superan "
            "los umbrales descriptivos."
        )
    else:
        st.success("No se detectaron cambios por encima de los umbrales.")

    reference = monitoring["reference"]
    observed = monitoring["observed"]
    changes = monitoring["changes"]
    columns = st.columns(4)
    columns[0].metric(
        "Transacciones observadas",
        f"{observed['transaction_count']:,}",
        f"{changes['transaction_count_relative_change']:.1%}",
    )
    columns[1].metric(
        "Monto observado",
        f"{observed['total_amount']:,.2f}",
        f"{changes['total_amount_relative_change']:.1%}",
    )
    columns[2].metric(
        "Monto promedio",
        f"{observed['average_amount']:,.2f}",
        f"{changes['average_amount_relative_change']:.1%}",
    )
    columns[3].metric(
        "Tasa de fraude",
        f"{observed['fraud_rate']:.1%}",
        f"{changes['fraud_rate_absolute_change']:+.1%}",
    )
    st.caption(
        f"Referencia: steps {reference['start_step']}–{reference['end_step']}; "
        f"observado: {observed['start_step']}–{observed['end_step']}."
    )

    type_rows = [
        {
            "Tipo": category,
            "Referencia": values["reference_share"] * 100,
            "Observado": values["observed_share"] * 100,
            "Cambio pp": values["percentage_point_change"] * 100,
        }
        for category, values in monitoring["type_mix"]["categories"].items()
    ]
    st.dataframe(
        pd.DataFrame(type_rows),
        hide_index=True,
        column_config={
            "Referencia": st.column_config.NumberColumn(format="%.2f%%"),
            "Observado": st.column_config.NumberColumn(format="%.2f%%"),
            "Cambio pp": st.column_config.NumberColumn(format="%+.2f"),
        },
    )
    st.caption(
        "Las proporciones de la tabla se comparan descriptivamente. PaySim es una "
        "simulación y el tramo final contiene solo transacciones etiquetadas como fraude."
    )

page_pager("pronosticos")
