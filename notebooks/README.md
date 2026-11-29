# Exploración

Notebooks de perfilado y experimentación. La lógica que alimenta resultados finales debe migrarse a `src/bankshield/`.

## Índice (estructura de la sección 23 de la propuesta)

| Notebook | Tema | Reporte que consume |
| --- | --- | --- |
| `01_eda/` | Exploración de las tres fuentes | Gold/Silver |
| `02_preparation/` | Calidad, outliers, codificación, escalamiento, balanceo | `feature_engineering` |
| `03_association/` | Apriori, FP-Growth, ECLAT | `associations_comparison` |
| `04_clustering/` | RFM/LRFM/CLV/ABC-XYZ y cuatro algoritmos | `customer_value` |
| `05_timeseries/` | Serie horaria, autocorrelación y pronósticos | Gold temporal |
| `06_graphs/` | Comunidades y relaciones | `graph_communities` |
| `07_regression/` | Regresión del monto | `model_comparison` |
| `08_classification/` | Clasificadores y SHAP/LIME | `model_comparison`, `explainability` |
| `09_nlp/` | Tópicos, términos y opiniones | `text_topics` |

Los notebooks solo leen artefactos generados por `scripts/`; no contienen lógica que no esté en `src/bankshield/`.
