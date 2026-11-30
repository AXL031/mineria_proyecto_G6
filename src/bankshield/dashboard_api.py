"""Cliente HTTP común de las páginas del panel para los reportes de cierre."""

import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.environ.get("BANKSHIELD_API_URL", "http://127.0.0.1:8000").rstrip("/")


def request_json(method, path, quiet=False, **kwargs):
    """Devuelve el JSON o ``None`` y muestra un mensaje accionable si falla (salvo ``quiet``)."""
    try:
        with st.spinner("Consultando la API…"):
            response = requests.request(method, f"{API_URL}{path}", timeout=60, **kwargs)
        if quiet and not response.ok:
            return None
        if response.status_code == 503:
            detail = response.json().get("detail", "Recurso no preparado.")
            st.error(f"No disponible: {detail}")
            from bankshield.ux import problem
            problem("missing")
            return None
        if response.status_code == 422:
            st.error("Los datos enviados no cumplen el contrato de entrada.")
            from bankshield.ux import problem
            problem("invalid")
            return None
        if response.status_code == 404:
            st.warning("El recurso solicitado no existe.")
            return None
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        if quiet:
            return None
        st.error("No se pudo consultar la API. Inicia la demo con scripts/start_demo.ps1 (o docker compose up) "
                 "y vuelve a cargar la página.")
        from bankshield.ux import problem
        problem("offline")
        return None


def insight(name):
    return request_json("GET", f"/api/insights/{name}")


def table(rows, rename=None, round_digits=4):
    frame = pd.DataFrame(rows)
    if rename:
        frame = frame.rename(columns=rename)
    return frame.round(round_digits) if not frame.empty else frame


def generated_caption(report):
    when = report.get("generated_at_utc", "")[:19].replace("T", " ")
    commit = (report.get("git") or {}).get("commit", "")
    st.caption(f"Reporte generado offline el {when} UTC" + (f" · commit {commit[:8]}" if commit else ""))
