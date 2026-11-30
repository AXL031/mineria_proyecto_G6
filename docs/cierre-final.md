# Cierre final — matriz rúbrica → evidencia (semana 16)

Referencia: `PROPUESTA_DE_PROYECTO.pdf` (DataSmart), secciones 4–26. El proyecto adapta el caso de
e-commerce al dominio financiero (BankShield) con tres fuentes públicas e independientes: PaySim
(transacciones simuladas), riesgo crediticio y reclamos CFPB. Las fuentes no se enlazan entre sí.

Rama de cierre: `feat/cierre-proyecto` (desde `main`, integra `cierre-semana-13` conservando la regresión de `main`).

## Cómo regenerar toda la evidencia

```powershell
git lfs pull
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
.venv-pruebas/Scripts/python.exe scripts/prepare_demo.py --scope full      # Bronze -> Silver -> Gold -> modelos
.venv-pruebas/Scripts/python.exe scripts/build_insights.py                 # reportes de cierre (insights)
.venv-pruebas/Scripts/python.exe -m unittest discover -s tests/unit        # pruebas
powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1            # API + panel
```

`scripts/build_insights.py` ejecuta, en orden: `compare_association_algorithms.py`,
`build_customer_value.py`, `build_graph_communities.py`, `build_text_topics.py`,
`build_model_insights.py`, `build_explainability.py` y `monitor_drift.py`. Cada uno escribe un JSON
estricto en `artifacts/reports/insights/` que la API sirve en `GET /api/insights/{nombre}`.

## Matriz de cumplimiento

| Sección de la propuesta | Requisito | Evidencia (código / API / panel) |
| --- | --- | --- |
| 4 | Problema, objetivos, metodología | [metodologia-y-negocio.md](metodologia-y-negocio.md) (CRISP-DM), [kpis-negocio.md](kpis-negocio.md) |
| 6 | Datos, diccionario, calidad | [datasets.md](datasets.md), [diccionario-datos.md](diccionario-datos.md), reportes Silver/Gold |
| 7 | Preguntas de negocio | Tabla de adaptación más abajo |
| 8a | Apriori, FP-Growth, ECLAT; support/confidence/lift | `models/association_algorithms.py`, `compare_association_algorithms.py`; `GET /api/insights/associations_comparison`; página **Reglas de asociación**. Selección validada: `GET /api/fraud/associations` |
| 8b | ≥ 2 técnicas de clustering; RFM, LRFM, CLV, ABC/XYZ | `models/customer_value.py` (K-Means, jerárquico Ward, DBSCAN, K-Medoids); página **Valor y clustering**; segmentos históricos en **Segmentos de cuentas** |
| 9 | Series temporales (ARIMA/SARIMA…) | Naive, estacional, Holt-Winters, ARIMA/SARIMA con backtesting: [pronosticos/](pronosticos), página **Pronósticos**; horizontes en [pronosticos/horizontes.md](pronosticos/horizontes.md) |
| 10 | Grafos: relaciones, comunidades, patrones | PageRank, patrones fan-in/fan-out, comparación red vs volumen ([grafos/](grafos)); comunidades Louvain/propagación en `models/graph_communities.py`, página **Comunidades** |
| 11 | Regresión (lineal, Ridge, Lasso, Elastic Net, RF, boosting) | Regresión oficial ([regresion/](regresion)); comparación ampliada en `GET /api/insights/model_comparison`, página **Modelos y preparación** |
| 12 | Clasificación (RF, GB, XGBoost, SVM, NB) | Fraude y crédito en producción; comparación de 6–7 clasificadores con CV en **Modelos y preparación** |
| 13 | Minería de textos (pipeline completo) | Clasificador TF-IDF de producto ([reclamos/](reclamos)); tópicos NMF/LDA, términos relacionados y aspectos en `models/text_topics.py`, página **Tópicos y opiniones** |
| 14 | Ingeniería de características: nuevas variables, integración, formateo, colinealidad, selección, PCA/LDA/QDA | `models/feature_lab.py`, `GET /api/insights/feature_engineering`, pestaña **Ingeniería de características** |
| 15 | Limpieza, balanceo (under/over/SMOTE/ADASYN), codificación, escalamiento, outliers (IQR/Z) | Silver por fuente + `feature_lab.py` (calidad del Bronze, comparación de estrategias), pestaña **Preparación de datos** |
| 16 | SHAP, LIME, feature importance, visualización | `bankshield/explain.py`; `POST /api/explain/fraud`, `POST /api/explain/credit`; página **Explicabilidad** |
| 17 | Monitoreo: performance, data drift, reentrenamiento, versionado, logging, auditoría | `bankshield/governance.py`, `monitor_drift.py` (PSI/KS, desempeño diario), `retrain_pipeline.py`, registro con `model_id` SHA-256, middleware de auditoría y `GET /api/audit`; página **Monitoreo y auditoría** |
| 18 | Aplicación web con dashboard | FastAPI + Streamlit: 16 páginas en 6 secciones, con página **Cómo funciona**, guía de uso en cada página y animaciones |
| 22–23 | Tecnologías y estructura (Docker, deployment) | `Dockerfile`, `docker-compose.yml`, `deployment/`, `railway.json`, [despliegue.md](despliegue.md); notebooks `01_eda` … `09_nlp` |

## Adaptación de las preguntas de negocio

| Pregunta de la propuesta (e-commerce) | Equivalente BankShield | Dónde se responde |
| --- | --- | --- |
| ¿Qué segmentos de clientes existen? ¿Cuáles tienen mayor valor? | Segmentos RFM/LRFM y grupos de clustering de cuentas receptoras; CLV y ABC | Valor y clustering |
| ¿Qué clientes podrían abandonar? | Cuentas «En riesgo» (alta recencia) y probabilidad de seguir activas del CLV | Valor y clustering |
| ¿Cómo evolucionan las ventas y cuál es la tendencia? | Volumen y monto transaccional por hora; pronóstico con backtesting | Pronósticos |
| ¿Qué factores explican el comportamiento? | Regresión del monto y SHAP/LIME de fraude y crédito | Regresión, Explicabilidad |
| ¿Qué productos se compran juntos? | Condiciones de operación que co-ocurren (tipo, tramos, banderas de saldo, fraude) | Reglas de asociación |
| ¿Qué clientes presentan cierta probabilidad de comportamiento? | Probabilidad de impago (crédito) y score de fraude por operación | Riesgo crediticio, Detección de fraude |
| ¿Qué productos/categorías están conectados? ¿Qué comunidades? | Productos, problemas y empresas de reclamos; red de cuentas PaySim | Comunidades, Redes |
| ¿Qué opinan los clientes? ¿Qué temas y términos aparecen? | Narrativas CFPB: tópicos, aspectos, términos relacionados | Reclamos y NLP, Tópicos y opiniones |
| ¿Por qué el modelo hizo esa predicción? | SHAP exacto y LIME por instancia | Explicabilidad |

## Pruebas

| Verificación | Resultado |
| --- | --- |
| Suite completa (`python -m unittest discover -s tests/unit`) | 419 pruebas aprobadas en Windows / Python 3.12 (30 de noviembre de 2026) |
| Preparación desde los tres CSV de Bronze | 21 etapas completadas. La síntesis vigente genera 9 KPIs y 30 comparaciones. |
| Reportes de cierre con datos reales | 9 de 9 regenerados (`scripts/build_insights.py`) |
| Recorrido contra la API real | 116 comprobaciones, con apertura de las 16 vistas y verificación de regresión, Naive/SARIMA, explicabilidad y auditoría. |
| Reproducción en otro entorno | Linux / Python 3.12, mismas huellas y métricas ([detalle](pruebas-reproduccion.md)) |

## Resultados principales

- **Asociaciones:** Apriori, FP-Growth y ECLAT encuentran los mismos conjuntos frecuentes; FP-Growth es el más rápido sin agregación.
- **Clustering:** K-Medoids y DBSCAN obtienen la mejor silueta; K-Means y Ward quedan cerca. Segmentos RFM: Alto valor, Frecuentes, Ocasionales y En riesgo.
- **Clasificación (crédito):** XGBoost lidera por ROC-AUC en validación cruzada, seguido del boosting histograma y Random Forest.
- **Regresión ampliada:** XGBoost obtiene el menor MAE; la regresión oficial conserva la referencia por tipo porque su regla se fijó antes de ver la prueba.
- **Explicabilidad:** el monto domina el score de fraude; el ingreso domina el riesgo crediticio.
- **Monitoreo:** el PSI marca deriva significativa en el tramo final de PaySim (cambio de régimen conocido) y estabilidad en validation/test.

## Límites

- PaySim es una simulación: montos sin moneda, 743 horas (≈31 días). Los resultados no describen clientes reales.
- Las asociaciones y explicaciones describen co-ocurrencias y modelos, no causas.
- Fuentes y licencias en [datasets.md](datasets.md): PaySim (CC BY-SA 4.0), crédito (CC0) y CFPB (datos públicos).
