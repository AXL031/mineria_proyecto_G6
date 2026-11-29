# Propuesta de operación del modelo: monitoreo y mantenimiento

```
Datos nuevos → Pipeline (Bronze → Silver → Gold) → Modelo (model_id) → Predicción (API)
      → Monitoreo (deriva + desempeño + auditoría) → ¿Deriva o caída? → Reentrenamiento → Nueva versión
```

| Elemento pedido | Implementación | Comando / endpoint |
| --- | --- | --- |
| Performance monitoring | PR-AUC, recall y tasa de alertas del modelo de fraude por día simulado (test y stress) | `scripts/monitor_drift.py` → `drift.paysim.fraud_performance` |
| Data drift | PSI (10 cuantiles de train) y Kolmogorov-Smirnov por variable y partición; PSI diario del monto; PSI anual de la mezcla de productos de reclamos | `GET /api/insights/drift` |
| Pipeline de reentrenamiento | Regla fijada de antemano: reentrenar si alguna variable tiene PSI ≥ 0,25 o la métrica cae > 20 %. Ejecuta las etapas de `prepare_demo.py` y regenera monitoreo y explicabilidad | `python scripts/retrain_pipeline.py [--execute] [--force]` |
| Versionado de modelos | `model_id` = SHA-256 del archivo; registro con fecha, tamaño y métricas resumidas | `GET /api/insights/model_registry`, `GET /api/monitoring/status` |
| Logging | Logger `bankshield.audit` (método, ruta, estado, latencia) | salida estándar de Uvicorn |
| Auditoría | Cada llamada a `/api` se agrega a `artifacts/logs/audit.jsonl` con `request_id`; sin cuerpos, IP ni datos personales | `GET /api/audit?limit=50`, encabezado `X-Request-ID` |

## Lectura de los umbrales

- PSI < 0,10: estable. 0,10–0,25: deriva moderada (vigilar). ≥ 0,25: deriva significativa.
- El tramo stress de PaySim (steps 719–743, solo fraudes) es un cambio conocido del simulador: el
  monitoreo debe detectarlo, y se informa también la decisión sin ese tramo para separar el
  cambio de régimen de la operación normal.

## Responsabilidades sugeridas

- Ejecución semanal de `monitor_drift.py` (o tras cada carga de datos).
- Revisión humana de la decisión antes de `--execute`; el script solo recomienda.
- Tras reentrenar, comparar el nuevo `model_id` y sus métricas con la versión anterior antes de
  reemplazarla en la API (el artefacto anterior se conserva por su huella).
