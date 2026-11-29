# Cierre final — matriz rúbrica → evidencia (semana 16)

Referencia: `PROPUESTA_DE_PROYECTO.pdf` (DataSmart), secciones 4–26. El proyecto adapta el caso de
e-commerce al dominio financiero (BankShield) con tres fuentes públicas e independientes: PaySim
(transacciones simuladas), riesgo crediticio y reclamos CFPB. Las fuentes no se enlazan entre sí.

Rama de trabajo: `feat/cierre-proyecto` (desde `main`, integra `cierre-semana-13` conservando la
regresión de `main`).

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
| 9 | Series temporales (ARIMA/SARIMA…) | Naive, estacional, Holt-Winters, ARIMA/SARIMA con backtesting: [pronosticos/](pronosticos/), página **Pronósticos**; horizontes en [pronosticos/horizontes.md](pronosticos/horizontes.md) |
| 10 | Grafos: relaciones, comunidades, patrones | PageRank, patrones fan-in/fan-out, comparación red vs volumen ([grafos/](grafos/)); comunidades Louvain/propagación en `models/graph_communities.py`, página **Comunidades** |
| 11 | Regresión (lineal, Ridge, Lasso, Elastic Net, RF, boosting) | Regresión oficial ([regresion/](regresion/)); comparación ampliada en `GET /api/insights/model_comparison`, página **Modelos y preparación** |
| 12 | Clasificación (RF, GB, XGBoost, SVM, NB) | Fraude y crédito en producción; comparación de 6–7 clasificadores con CV en **Modelos y preparación** |
| 13 | Minería de textos (pipeline completo) | Clasificador TF-IDF de producto ([reclamos/](reclamos/)); tópicos NMF/LDA, términos relacionados y aspectos en `models/text_topics.py`, página **Tópicos y opiniones** |
| 14 | Ingeniería de características: nuevas variables, integración, formateo, colinealidad, selección, PCA/LDA/QDA | `models/feature_lab.py`, `GET /api/insights/feature_engineering`, pestaña **Ingeniería de características** |
| 15 | Limpieza, balanceo (under/over/SMOTE/ADASYN), codificación, escalamiento, outliers (IQR/Z) | Silver por fuente + `feature_lab.py` (calidad del Bronze, comparación de estrategias), pestaña **Preparación de datos** |
| 16 | SHAP, LIME, feature importance, visualización | `bankshield/explain.py`; `POST /api/explain/fraud`, `POST /api/explain/credit`; página **Explicabilidad** |
| 17 | Monitoreo: performance, data drift, reentrenamiento, versionado, logging, auditoría | `bankshield/governance.py`, `monitor_drift.py` (PSI/KS, desempeño diario), `retrain_pipeline.py`, registro con `model_id` SHA-256, middleware de auditoría y `GET /api/audit`; página **Monitoreo y auditoría** |
| 18 | Aplicación web con dashboard | FastAPI + Streamlit: 15 páginas en 6 secciones (Inicio, Riesgo y fraude, Transacciones, Texto, Minería de patrones, Modelos y gobierno) |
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

## Límites que se declaran

- PaySim es una simulación: montos sin moneda, 743 horas (≈31 días). Los resultados no describen
  clientes reales.
- La semántica original de `loan_status` y la procedencia exacta de las copias públicas quedan como
  confirmación humana pendiente ([datasets.md](datasets.md)).
- Las explicaciones y asociaciones describen modelos y co-ocurrencias, no causas.
- Aceptaciones cruzadas, reproducción en otra PC y CI remoto requieren evidencia humana; no se
  simulan con una ejecución automática.
