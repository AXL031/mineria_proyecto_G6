# Matriz de entregables y responsables

Referencia: entregables del curso (semanas 7, 10, 13 y 16) y `PROPUESTA_DE_PROYECTO.pdf`. «Desarrollado» indica implementación ejecutada con evidencia en el repositorio. La correspondencia detallada con la rúbrica está en el [cierre final](cierre-final.md).

| ID / semana | Requisito | Estado | Encargado | Evidencia / ejecución | Límite técnico |
| --- | --- | --- | --- | --- | --- |
| S7-01 / 7 | Problema | Desarrollado | Equipo; Angel consolida ANG-03. | [Negocio](metodologia-y-negocio.md), bases y contexto. | Alcance académico; no impacto bancario validado. |
| S7-02 / 7 | Objetivos | Desarrollado | Equipo; Angel consolida. | Objetivo general y ocho objetivos verificables en [metodología](metodologia-y-negocio.md). | No prometer liquidez bancaria ni límites crediticios. |
| S7-03 / 7 | Preguntas de negocio | Desarrollado | Cada responsable; Angel consolida. | Tabla pregunta → indicador → responsable en [negocio](metodologia-y-negocio.md). | Fuentes independientes. |
| S7-04 / 7 | KPIs | Desarrollado | Angel consolida; cada dueño aporta su indicador. | [Fichas generadas](kpis-negocio.md); `scripts/build_academic_evidence.py`, JSON académico con huellas. | Metas de negocio sin validación; métricas técnicas no son ahorro observado. |
| S7-05 / 7 | Dataset | Desarrollado | Cueva–Taco PaySim; Sevan crédito; Angel reclamos. | [Inventario y consulta de fuentes](datasets.md), Bronze/LFS y SHA-256. | — |
| S7-06 / 7 | Diccionario de datos | Desarrollado | Cueva–Taco, Sevan y Angel. | [Diccionario de 41 campos originales](diccionario-datos.md) y contratos derivados. | — |
| S7-07 / 7 | EDA | Desarrollado | Cueva–Taco transacciones; Sevan crédito; Angel reclamos; Gerardo temporal; Rhamses red. | Perfiles por fuente, `profile_*.py`, `analyze_forecast_series.py`; [exploración](pronosticos/exploracion-serie.md). | Gráficos/tablas describen las poblaciones observadas. |
| S7-08 / 7 | Calidad de datos | Desarrollado | Taco patrón; Sevan/Angel sus fuentes. | Contratos/reportes Silver y Gold; `build_*.py` y pruebas. | Las anomalías reales se registran, no se borran para mejorar métricas. |
| S7-09 / 7 | Metodología | Desarrollado | Equipo; Angel consolida. | [CRISP-DM aplicado](metodologia-y-negocio.md), decisiones y evidencia por fase. | KDD/SEMMA son referencias; CRISP-DM conduce el proceso. |
| S10-01 / 10 | Dataset procesado | Desarrollado | Taco D1/transacciones; Sevan crédito; Angel reclamos; Gerardo temporal. | Silver/Gold y D1: 6,362,620 filas, nueve controles; [contrato](transacciones/contrato-analitico.md). | Derivados fuera de Git, se reconstruyen. |
| S10-02 / 10 | Feature engineering | Desarrollado | Cada dueño; Taco D1. | Variables/bins, contrato de [regresión](regresion/contrato-variables.md), pruebas de invariancia. | Transformadores aprendidos solo en train. |
| S10-03 / 10 | Modelos de asociación | Desarrollado | Cueva, CUE-01. | `mine_associations.py`, API `/api/fraud/associations`, sección Fraude; [reporte real](fraude/asociaciones-descubiertas.md). | reglas simuladas, solapadas y no causales. |
| S10-04 / 10 | Primer prototipo | Desarrollado | Rhamses–Angel, cada dueño su vista. | FastAPI y Streamlit, siete páginas; `start_demo.ps1`. | Aplicación local; una capacidad puede devolver 503 sin artefacto. |
| S10-05 / 10 | Resultados preliminares | Desarrollado | Cada dueño; Angel consolida. | Reportes y [síntesis comparativa](evaluacion-comparativa.md). | Se incluyen resultados desfavorables. |
| S13-01 / 13 | Clustering | Desarrollado | Taco, TAC-02. | `segment_transactions.py`; [reporte](transacciones/segmentacion.md), API/página Segmentos. | Cuentas con >=10 recepciones; k elegido con KMeans |
| S13-02 / 13 | Series temporales | Desarrollado | Gerardo, GER-03. | Backtesting Naive/estacional/Holt-Winters; scripts evaluate_forecast_*; API/panel. | Horas simuladas; Naive conserva menor MAE, sin promesa de precisión operativa. |
| S13-03 / 13 | Grafos | Desarrollado | Rhamses, RHA-01. | `evaluate_graph_alerts.py`; [comparación](grafos/comparacion-alertas.md), `/api/graphs/evaluation`. | Prefijo no aleatorio, retrospectivo |
| S13-04 / 13 | Regresión | Desarrollado | Sevan, SEV-01. | `train_regression.py`; [métricas reales](regresion/resultados-modelo.md), `/api/regression/*`, página 07. | Mediana por tipo gana en validation; stress separado; no es una alerta ni recomendación de crédito. |
| S13-05 / 13 | Evaluación comparativa | Desarrollado | Cada dueño; Angel consolida ANG-03. | [Síntesis generada](evaluacion-comparativa.md), JSON académico y huellas de reportes. | No comparar métricas de tareas/poblaciones distintas |

## Semana 16 — producto final

| ID / semana | Requisito | Estado técnico | Evidencia |
| --- | --- | --- | --- |
| S16-01 / 16 | Aplicación web | Desarrollado | FastAPI + Streamlit, 16 páginas con guía y animaciones; `Dockerfile`, `docker-compose.yml`, [despliegue](despliegue.md). |
| S16-02 / 16 | Dashboard | Desarrollado | Secciones Minería de patrones y Modelos y gobierno; portada con todos los módulos. |
| S16-03 / 16 | Clasificación | Desarrollado y comparado | Fraude y crédito; comparación de clasificadores con CV en [cierre final](cierre-final.md). |
| S16-04 / 16 | Minería de textos | Desarrollado | Clasificador de producto + tópicos NMF/LDA, términos relacionados y aspectos. |
| S16-05 / 16 | Explicabilidad | Desarrollado | SHAP exacto, LIME, permutación; `POST /api/explain/fraud` y `/credit`. |
| S16-06 / 16 | Monitoreo | Desarrollado | Deriva PSI/KS, desempeño diario, reentrenamiento, registro y auditoría ([operación](monitoreo-y-mantenimiento.md)). |
| S16-07 / 16 | Documentación | Desarrollado | [Cierre final](cierre-final.md), notebooks `01_eda`–`09_nlp`, guías de despliegue y monitoreo. |
| S16-08 / 16 | Presentación y sustentación | Desarrollado | [Guion de sustentación](sustentacion.md) con recorrido del panel, resultados y preguntas esperadas. |

## Verificación integral

`prepare_demo.py --scope full` prepara dependencias y artefactos; `verify_demo.py --profile full` exige asociaciones, regresión y comparación de grafos, además de los seis módulos originales. El verificador usa HTTP y AppTest con controles identificados por etiqueta/key. Publica un reporte incluso ante fallo y marca el historial P2 como `skipped_optional` si no se exige.

Los comandos y resultados finales están en el [cierre final](cierre-final.md) y la [guía de pruebas](pruebas-reproduccion.md).
