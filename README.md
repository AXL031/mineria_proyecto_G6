# BankShield Analytics

Plataforma académica de minería de datos y analítica financiera del Grupo 6. Adapta la propuesta *DataSmart* (e-commerce) al dominio bancario con tres fuentes públicas e independientes: transacciones simuladas **PaySim**, **riesgo crediticio** y **reclamos CFPB**. No existe una llave de cliente común entre ellas.

**Arquitectura:** Bronze (CSV originales) → Silver (limpio y tipado) → Gold (marts y variables) → modelos y análisis offline → API FastAPI → panel Streamlit.

## Inicio rápido

Requiere Python 3.12 y Git LFS. En PowerShell, desde la raíz:

```powershell
git lfs pull
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
.venv-pruebas/Scripts/python.exe scripts/prepare_demo.py --scope full   # Silver, Gold y modelos
.venv-pruebas/Scripts/python.exe scripts/build_insights.py              # reportes de cierre
powershell -ExecutionPolicy Bypass -File scripts/start_demo.ps1         # API + panel
```

- Panel: http://127.0.0.1:8501 — la página **Cómo funciona** explica el recorrido completo.
- API y documentación OpenAPI: http://127.0.0.1:8000/docs
- Detener: `powershell -ExecutionPolicy Bypass -File scripts/stop_demo.ps1`
- Pruebas: `.venv-pruebas/Scripts/python.exe -m unittest discover -s tests/unit`
- Ejecutar `.venv-pruebas/Scripts/python.exe scripts/verify_local_delivery.py` para comprobar la API real y las 16 vistas.

Los reportes de cierre (`artifacts/reports/insights/*.json`) ya están versionados: el panel los muestra aunque no se regeneren. Con Docker: `python scripts/build_deploy_bundle.py` y `docker compose up --build`.

## Funcionalidades

| Sección del panel | Qué hace | Técnicas |
| --- | --- | --- |
| Detección de fraude | Puntúa una operación y muestra métricas y asociaciones | Gradient boosting, umbral por validación, reglas Apriori |
| Riesgo crediticio | Probabilidad calibrada de impago y factores | Boosting calibrado, oclusión, SHAP/LIME |
| Regresión del monto | Estima el monto de una operación | Referencia por tipo, Ridge, boosting |
| Redes de transacciones | Topología, subgrafos, patrones, comparación red vs volumen | Grafos dirigidos, PageRank, fan-in/fan-out |
| Pronósticos | Volumen y monto por hora con backtesting | Naive, estacional, Holt-Winters, ARIMA/SARIMA |
| Segmentos de cuentas | Grupos de cuentas receptoras | K-Means con referencia por cuantiles |
| Reclamos y NLP | Producto sugerido por narrativa, tendencias, errores | TF-IDF + regresión logística |
| Tópicos y opiniones | Temas, términos relacionados y aspectos | NMF, LDA, similitud coseno |
| Reglas de asociación | Comparación de algoritmos sobre las mismas cestas | Apriori, FP-Growth, ECLAT |
| Valor y clustering | Valor de cuentas y segmentación | RFM, LRFM, CLV, ABC/XYZ; K-Means, Ward, DBSCAN, K-Medoids |
| Comunidades | Productos, problemas y empresas conectados | Louvain, propagación de etiquetas |
| Modelos y preparación | Calidad, ingeniería de características, comparación y versiones | IQR/Z-score, SMOTE/ADASYN, VIF, PCA/LDA/QDA, 7 clasificadores, 7 regresores |
| Explicabilidad | Por qué el modelo predice lo que predice | SHAP exacto, LIME, permutación |
| Monitoreo y auditoría | Deriva, desempeño, reentrenamiento y registro de llamadas | PSI, Kolmogorov-Smirnov, `model_id` SHA-256 |

## Documentación

- [Cierre final: rúbrica → evidencia](docs/cierre-final.md) y [matriz de entregables](docs/matriz-entregables.md).
- [Metodología y preguntas de negocio](docs/metodologia-y-negocio.md), [KPIs](docs/kpis-negocio.md), [evaluación comparativa](docs/evaluacion-comparativa.md).
- [Inventario y licencias de datos](docs/datasets.md) y [diccionario](docs/diccionario-datos.md).
- [Pruebas y reproducción](docs/pruebas-reproduccion.md), [despliegue](docs/despliegue.md), [monitoreo y mantenimiento](docs/monitoreo-y-mantenimiento.md).
- [Guion de sustentación](docs/sustentacion.md) y notebooks `notebooks/01_eda` … `09_nlp`.
- Resultados por módulo: [fraude](docs/fraude/resultados-entrenamiento.md), [crédito](docs/credito/resultados-modelo.md), [regresión](docs/regresion/resultados-modelo.md), [grafos](docs/grafos/comparacion-alertas.md), [pronósticos](docs/pronosticos/resultados-holt-winters.md), [segmentos](docs/transacciones/segmentacion.md), [reclamos](docs/reclamos/resultados-modelo.md).
- [Historial interno del equipo](docs/historial/README.md) (no forma parte de la entrega).

## Estructura

| Ruta | Contenido |
| --- | --- |
| `data/bronze/` | CSV originales (Git LFS) |
| `data/silver/`, `data/gold/` | Datos limpios y marts (se regeneran; fuera de Git) |
| `src/bankshield/` | Ingesta, transformaciones, variables, modelos, servicios, explicabilidad y gobierno |
| `api/`, `dashboard/` | API FastAPI y panel Streamlit |
| `scripts/` | Comandos reproducibles de preparación, entrenamiento y reportes |
| `artifacts/` | Modelos y reportes generados (solo `reports/insights` se versiona) |
| `notebooks/`, `docs/`, `tests/` | Exploración, documentación y pruebas |
| `Dockerfile`, `docker-compose.yml`, `deployment/` | Empaquetado y despliegue |

## Límites

PaySim es una simulación (743 horas, montos sin moneda). Los resultados son exploratorios: no constituyen política bancaria, recomendación de crédito ni evidencia de ahorro real. Las asociaciones y explicaciones describen co-ocurrencias y modelos, no causas.
