# Guion de sustentación (20–25 minutos)

Recorrido sugerido con el panel abierto en http://127.0.0.1:8501 y la API en http://127.0.0.1:8000/docs.

| # | Bloque | Minutos | Qué mostrar | Mensaje clave |
| --- | --- | ---: | --- | --- |
| 1 | Problema y datos | 2 | Página **Cómo funciona**; [datasets](datasets.md) | Tres fuentes públicas e independientes adaptan el caso e-commerce a banca. |
| 2 | Arquitectura | 2 | Diagrama Bronze → Silver → Gold → modelos → API → panel | Todo se entrena offline; la API solo lee artefactos versionados. |
| 3 | Preparación y calidad | 2 | **Modelos y preparación** → Preparación de datos | Faltantes, duplicados, inconsistencias, outliers IQR/Z, balanceo SMOTE/ADASYN. |
| 4 | Ingeniería de características | 2 | Pestaña Ingeniería de características | Colinealidad/VIF, selección por importancia, PCA/LDA/QDA. |
| 5 | Asociaciones | 2 | **Reglas de asociación** | Apriori, FP-Growth y ECLAT dan los mismos conjuntos; FP-Growth es el más rápido. |
| 6 | Clustering y valor | 2 | **Valor y clustering** | RFM/LRFM/CLV/ABC-XYZ; cuatro algoritmos con silueta, DB y CH. |
| 7 | Series temporales | 2 | **Pronósticos** | Backtesting de origen expansivo; Naive se mantiene si gana; horizontes justificados. |
| 8 | Grafos y comunidades | 2 | **Redes** y **Comunidades** | PageRank y patrones; comunidades de productos y problemas de reclamos. |
| 9 | Clasificación y regresión | 2 | **Fraude**, **Crédito**, **Regresión**, comparación de modelos | XGBoost y boosting lideran; la referencia simple se respeta cuando gana. |
| 10 | Texto | 2 | **Reclamos y NLP**, **Tópicos y opiniones** | Pipeline completo, tópicos NMF/LDA y aspectos. |
| 11 | Explicabilidad | 2 | **Explicabilidad** → explicar una operación en vivo | SHAP suma exactamente la predicción; LIME confirma la dirección. |
| 12 | Monitoreo y despliegue | 2 | **Monitoreo y auditoría**; [despliegue](despliegue.md) | PSI detecta el cambio del tramo final; regla de reentrenamiento; auditoría por llamada. |
| 13 | Cierre | 1 | [Cierre final](cierre-final.md) | Cada requisito tiene código, endpoint, página y prueba. |

## Preguntas esperadas

- **¿Por qué PaySim y no datos reales?** Los datos transaccionales reales son privados; PaySim se calibró con registros reales de dinero móvil y es estándar en investigación de fraude.
- **¿Por qué la referencia simple gana en regresión?** La regla de selección se fijó antes de ver la prueba; con dos variables de entrada el tipo de operación explica casi todo el monto.
- **¿El modelo de fraude usa información futura?** No: solo `type`, `amount` y `oldbalanceOrg`, disponibles antes de la operación; la partición es temporal.
- **¿Por qué no hay pronóstico a 90 días?** La serie tiene 31 días; ver [horizontes](pronosticos/horizontes.md).
- **¿Cómo se sabe cuándo reentrenar?** PSI ≥ 0,25 o caída de la métrica > 20 % activan `retrain_pipeline.py`.
