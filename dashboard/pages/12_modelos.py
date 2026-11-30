"""Preparación de datos, ingeniería de características, comparación y registro de modelos."""

import altair as alt
import pandas as pd
import streamlit as st

from bankshield.dashboard_api import generated_caption, insight, table
from bankshield.ui import configure_page, page_guide
from bankshield.ux import page_intro, page_pager, problem

configure_page(page_title="Modelos | BankShield", page_icon=":material/science:", layout="wide")
page_intro("modelos")
st.caption("Técnicas de preparación e ingeniería de características y comparación de clasificadores y regresores con la misma partición.")

features = insight("feature_engineering")
comparison = insight("model_comparison")
registry = insight("model_registry")

tab_prep, tab_fe, tab_cmp, tab_reg = st.tabs(["Preparación de datos", "Ingeniería de características",
                                              "Comparación de modelos", "Registro de versiones"])


def metric_frame(results, columns=("roc_auc", "pr_auc", "f1", "recall", "precision")):
    return pd.DataFrame([{"Variante": name, **{c: value.get(c) for c in columns}} for name, value in results.items()]).round(4)


with tab_prep:
    if features:
        generated_caption(features)
        quality = features["quality_bronze"]
        columns = st.columns(3)
        columns[0].metric("Filas Bronze", f"{quality['rows']:,}")
        columns[1].metric("Duplicados", quality["duplicates"])
        columns[2].metric("Columnas con faltantes", len(quality["missing"]))
        st.markdown("**Valores faltantes**")
        st.dataframe(pd.DataFrame([{"Columna": k, "Faltantes": v, "Proporción": quality["missing_share"][k]}
                                   for k, v in quality["missing"].items()]).round(4), hide_index=True)
        st.markdown("**Valores inconsistentes**")
        st.dataframe(pd.DataFrame([{"Regla": k, "Filas": v} for k, v in quality["inconsistent"].items()]), hide_index=True)
        st.markdown("**Outliers (IQR y Z-score > 3)**")
        st.dataframe(pd.DataFrame([{"Columna": k, **v} for k, v in quality["outliers"].items()]).round(2), hide_index=True)
        outliers = features["outliers"]
        st.dataframe(metric_frame({"Sin tratar": outliers["logistic_raw"], "Winsorizado (IQR)": outliers["logistic_winsorized"]}),
                     hide_index=True)
        st.markdown("**Balanceo de clases** (solo en train; test conserva la prevalencia)")
        balancing = metric_frame(features["balancing"]["strategies"])
        st.dataframe(balancing, hide_index=True, width="stretch")
        st.altair_chart(alt.Chart(balancing.melt("Variante", ["recall", "precision", "f1"])).mark_bar().encode(
            x="value:Q", y="Variante:N", color="variable:N", yOffset="variable:N"), width="stretch")
        st.markdown("**Escalamiento y codificación**")
        left, right = st.columns(2)
        left.dataframe(metric_frame(features["scaling_encoding"]["scaling"]), hide_index=True)
        right.dataframe(metric_frame(features["scaling_encoding"]["encoding"]), hide_index=True)
        with st.expander("Tratamiento aplicado"):
            for key, value in quality["treatment"].items():
                st.markdown(f"- **{key}:** {value}")
with tab_fe:
    if features:
        st.markdown("**Nuevas variables**")
        st.dataframe(pd.DataFrame([{"Variable": k, "Definición": v} for k, v in features["new_features"].items()]), hide_index=True)
        st.caption(features["integration"] + " " + features["formatting"])
        collinear = features["collinearity"]
        st.markdown(f"**Colinealidad** (|r| ≥ {collinear['threshold']}): se eliminan {', '.join(collinear['dropped']) or 'ninguna'}")
        st.dataframe(pd.DataFrame(collinear["pairs"]).round(4), hide_index=True)
        vif = pd.DataFrame([{"Variable": k, "VIF antes": v, "VIF después": collinear["vif_after"].get(k)}
                            for k, v in collinear["vif_before"].items()]).round(2)
        st.dataframe(vif, hide_index=True)
        selection = features["selection"]
        st.markdown(f"**Selección por importancia** — {selection['rule']}")
        ranking = pd.DataFrame(selection["ranking"]).head(15)
        st.altair_chart(alt.Chart(ranking).mark_bar().encode(x="rf_importance:Q", y=alt.Y("feature:N", sort="-x")), width="stretch")
        st.dataframe(metric_frame({"Todas": selection["logistic_all_features"], "Seleccionadas": selection["logistic_selected"]}), hide_index=True)
        dims = features["dimensionality"]
        st.markdown(f"**Reducción de dimensionalidad** — PCA conserva 90% de varianza con {dims['pca_components_90']} de "
                    f"{dims['input_dimensions']} dimensiones.")
        st.line_chart(pd.DataFrame({"Varianza acumulada": dims["pca_cumulative"]}))
        st.dataframe(metric_frame({"Logística completa": dims["logistic_full"], "Logística sobre PCA": dims["logistic_on_pca"],
                                   "LDA": dims["lda"], "LDA (numéricas)": dims["lda_numeric"], "QDA (numéricas)": dims["qda_numeric"]}),
                     hide_index=True)
with tab_cmp:
    if comparison:
        generated_caption(comparison)
        cls = comparison["classification"]
        st.markdown(f"**Clasificación — {cls['task']}.** {cls['selection_rule']} Elegido: **{cls['selected_by_cv']}**.")
        frame = pd.DataFrame([{"Modelo": name, "AUC CV": v["cv_roc_auc_mean"], "± CV": v["cv_roc_auc_std"],
                               "AUC test": v["roc_auc"], "PR-AUC": v["pr_auc"], "F1": v["f1"], "Recall": v["recall"],
                               "Precisión": v["precision"], "Seg. ajuste": v["fit_seconds"]} for name, v in cls["models"].items()]).round(4)
        st.dataframe(frame.sort_values("AUC CV", ascending=False), hide_index=True, width="stretch")
        st.caption(cls["note"])
        regression = comparison.get("regression", {})
        if "models" in regression:
            st.markdown(f"**Regresión — {regression['task']}.** Mejor por MAE: **{regression['best_by_mae']}**.")
            st.dataframe(pd.DataFrame([{"Modelo": k, **v} for k, v in regression["models"].items()]).round(3),
                         hide_index=True, width="stretch")
            st.caption(regression["note"])
with tab_reg:
    if registry:
        generated_caption(registry)
        st.caption(registry["versioning"])
        st.dataframe(pd.DataFrame([{"Módulo": m["module"], "Artefacto": m["artifact"], "model_id": m["model_id"][:16] + "…",
                                    "Tamaño (KB)": round(m["bytes"] / 1024, 1), "Modificado (UTC)": m["modified_utc"][:19],
                                    "Resumen": ", ".join(f"{k}={v}" for k, v in m["metrics"].items() if not isinstance(v, dict))}
                                   for m in registry["models"]]), hide_index=True, width="stretch")

page_pager("modelos")
