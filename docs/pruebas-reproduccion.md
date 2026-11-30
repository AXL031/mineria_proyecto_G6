# Pruebas y reproducción

Guía para instalar, probar y reproducir BankShield de punta a punta. El estado de cada requisito está en el [cierre final](cierre-final.md).

## Estado

| Verificación | Resultado |
| --- | --- |
| Suite unitaria (`unittest`, fixtures pequeños, HTTP con `TestClient`, páginas con `AppTest`) | Aprobada completa (ver conteo en [cierre final](cierre-final.md#pruebas)). |
| Preparación completa (`prepare_demo.py --scope full`) | Etapas sin nombres duplicados; regresión y asociaciones regeneradas con datos reales. |
| Reportes de cierre (`build_insights.py`) | Los nueve reportes generados con los CSV completos. |
| Reproducción en otro entorno | Clon limpio en Linux, Python 3.12, 2 vCPU y 3 GB de RAM (29 de noviembre de 2026); huellas de D1 y métricas idénticas a las de Windows. |
| Panel y API | `verify_local_delivery.py` abre las 16 vistas con AppTest contra una API real en localhost. También verifica predicciones, Naive/SARIMA, reportes analíticos, explicabilidad y auditoría. |

## Reproducción en un entorno distinto (29 de noviembre de 2026)

Clon limpio de la rama de cierre, con los tres CSV completos copiados desde Git LFS. Huella D1 `a4c6f55ec8dbb5351b8f2b6f5b8be59e8c4c4696fbc4815f22b6cdc1234960ea`, igual a la de la PC de Windows.

| Paso | Comando | Tiempo |
| --- | --- | ---: |
| Regresión del monto | `scripts/train_regression.py` | 43 s |
| Asociaciones (Apriori acotado) | `scripts/mine_associations.py` | 99 s |
| Apriori vs FP-Growth vs ECLAT | `scripts/compare_association_algorithms.py` | ~60 s |
| RFM/LRFM/CLV/ABC-XYZ y clustering | `scripts/build_customer_value.py` | 62 s |
| Comunidades | `scripts/build_graph_communities.py` | 126 s |
| Tópicos y opiniones | `scripts/build_text_topics.py` | 90 s |
| Comparación de clasificadores / regresores | `scripts/build_model_insights.py --part classification` / `--part regression` | 105 s / 36 s |
| Explicabilidad | `scripts/build_explainability.py` | 145 s |
| Deriva, registro y auditoría | `scripts/monitor_drift.py` | 21 s |

La regresión reprodujo exactamente las métricas documentadas (referencia por tipo seleccionada; MAE test 109,132.80).

## 1. Preparar el entorno

Requiere Python 3.11 o posterior; usar 3.12 para aproximarse al entrenamiento inicial de fraude. Verificar el intérprete antes de crear el entorno. Si `python` apunta al alias de Microsoft Store y falla, usar la ruta de un Python instalado o `py -3.12` si el lanzador está disponible.

```powershell
py -3.12 --version
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
```

El script crea el entorno si no existe, exige Python 3.12, instala
`requirements/common.txt`, ejecuta `pip check` y la suite completa. Se detiene
si un paso falla. Admite `-PythonExecutable 'C:\ruta\python.exe'` cuando no
existe el lanzador `py`, y `-SkipTests` para instalar sin verificar la suite.
`ExecutionPolicy Bypass` solo afecta ese proceso de PowerShell.

Los extras de `pyproject.toml` conservan los rangos compatibles de desarrollo.
Para instalar el conjunto exacto validado en GER-01, añadir `-UseLock` al
instalador; el proyecto local se instala después sin resolver versiones nuevas.
Para recargar modelos históricos, contrastar también las versiones de sus
`metrics.json`; el lock actual no promete reproducir cualquier entorno anterior.
No copiar `.venv` entre equipos: recrearlo con el instalador.

`.venv-pruebas/` debe permanecer fuera de Git. No es necesario activar el entorno si se usa su ejecutable explícitamente.

## 2. Comprobar Bronze y ejecutar pruebas

Los CSV usan Git LFS. En un clon nuevo, confirmar que son archivos completos y no punteros; los tamaños y huellas esperados están en [datasets.md](datasets.md).

```powershell
git lfs version
git lfs pull
Get-Item data/bronze/transactions/*.csv, data/bronze/credit/*.csv, data/bronze/complaints/*.csv | Select-Object Name,Length
.venv-pruebas/Scripts/python.exe -m unittest discover -s tests/unit -v
```

La suite requiere todos los módulos importados y permiso de escritura en directorios temporales. Si una restricción del entorno impide escribir allí, usar una carpeta temporal propia y permitida o ejecutar en un entorno local autorizado. Un error por dependencia o permisos no prueba que la lógica del módulo sea incorrecta, pero impide declarar la suite aprobada.

## 3. Probar Silver y Gold sin sustituir reportes completos

La prueba rápida escribe sus salidas en rutas separadas. La muestra de primeras filas solo comprueba el pipeline; no debe usarse para evaluar pronósticos ni representar toda la fuente.

```powershell
.venv-pruebas/Scripts/python.exe scripts/build_silver.py --limit 100000 --output data/silver/smoke/transactions.parquet --quality-json artifacts/reports/smoke/silver.json --quality-markdown artifacts/reports/smoke/silver.md
.venv-pruebas/Scripts/python.exe scripts/build_forecast_gold.py --input data/silver/smoke/transactions.parquet --output data/gold/smoke/transactions_hourly.parquet --quality-json artifacts/reports/smoke/gold.json --quality-markdown artifacts/reports/smoke/gold.md
```

Después, ejecutar el recorrido completo. Estos comandos regeneran los reportes Markdown versionados: revisar el diff antes de guardarlos como una nueva entrega.

```powershell
.venv-pruebas/Scripts/python.exe scripts/build_silver.py
.venv-pruebas/Scripts/python.exe scripts/build_forecast_gold.py
.venv-pruebas/Scripts/python.exe scripts/analyze_forecast_series.py
```

Aceptar cuando Silver conserva 6,362,620 filas para esta fuente, no hay rechazos y pasan sus controles; Gold temporal tiene 743 filas, conserva cantidad/monto/fraudes y no tiene nulos. Comparar con los reportes versionados. Los métodos temporales ya están evaluados; para reconstruir monitoreo y comparación, consultar `scripts/README.md`.

El siguiente recorrido verifica la entrega sobre los archivos de Git LFS. Ejecutarlo desde la raíz.

```powershell
.venv-pruebas/Scripts/python.exe scripts/prepare_demo.py --scope full
.venv-pruebas/Scripts/python.exe scripts/verify_local_delivery.py
```

El primer comando guarda el manifiesto en `artifacts/reports/demo/preparation-manifest.json` y la síntesis en `artifacts/reports/academic/`. El segundo levanta API y panel en puertos libres, registra cada comprobación en `artifacts/reports/cierre-delivery-check.json` y detiene sus procesos. En GitHub Actions, ejecutar manualmente **Pruebas Python** con la opción `demo` habilitada para repetir este recorrido y conservar los reportes de la corrida.

El mart transaccional y la segmentación requieren Silver completo y se reconstruyen así:

```powershell
.venv-pruebas/Scripts/python.exe scripts/build_gold_transactions.py
.venv-pruebas/Scripts/python.exe scripts/segment_transactions.py
```

Estos comandos regeneran reportes versionados: revisar el diff antes de guardar. La configuración está en `configs/segments.json`. Se generan `data/gold/segments/account_segments.parquet` y `artifacts/reports/segments.json`, excluidos de Git. El reporte nuevo documenta 146,629 cuentas, k=2, silueta 0.2305 y ARI 0.7280; fraude queda fuera de `CLUSTER_COLUMNS`.

Con API y panel iniciados, consultar `/api/segments/summary`, `/api/segments/0/accounts?limit=50&offset=0` y una cuenta existente de la respuesta; comprobar perfiles y cuentas en Segmentos. Sin artefactos, la API devuelve 503; recursos desconocidos devuelven 404 y límites inválidos 422. `BANKSHIELD_SEGMENTS_PARQUET` y `BANKSHIELD_SEGMENTS_REPORT` permiten rutas alternativas. Para ensayar esos endpoints sin abrir el panel:

```powershell
.venv-pruebas/Scripts/python.exe scripts/verify_segments.py
```

Deja 18 comprobaciones y la evidencia en `artifacts/reports/segments-http-check.json`.

La tabla analítica compartida (D1) también parte del Silver completo y alimenta las ampliaciones de asociaciones y regresión:

```powershell
.venv-pruebas/Scripts/python.exe scripts/build_analytics_transactions.py --config configs/analytics.json
```

Se acepta cuando el reporte declara 6,362,620 filas, cero excluidas, nueve controles aprobados, particiones `train` 4,463,587 / `validation` 980,416 / `test` 918,321 / `stress` 296 y huellas Silver `47C786D9…C2E46C`, dataset `A4C6F55E…234960EA` y esquema de bins `54685F5B…1AD9386`. El proceso tarda ~21 s y es determinista: dos corridas seguidas dan la misma huella. Para desarrollo existe un fixture de 60 filas:

```powershell
.venv-pruebas/Scripts/python.exe scripts/build_analytics_transactions.py --write-fixture artifacts/reports/analytics/fixture
```

El contrato, las particiones y los controles están en el [contrato analítico](transacciones/contrato-analitico.md). La partición `stress` (steps 719–743) se informa aparte y no selecciona modelos, bins, reglas ni umbrales.

## 4. Probar fraude local

Si hay un modelo compatible disponible:

```powershell
.venv-pruebas/Scripts/python.exe scripts/predict_fraud.py --type TRANSFER --amount 1000 --origin-balance 500
```

Aceptar cuando devuelve `score`, `alert`, `threshold` y `score_is_calibrated=false`. No exigir una alerta específica para ese ejemplo sin contrastar el modelo cargado. Para reconstruir los artefactos en otro clon:

```powershell
.venv-pruebas/Scripts/python.exe scripts/profile_fraud.py
.venv-pruebas/Scripts/python.exe scripts/train_fraud.py
```

El entrenamiento completo necesita memoria para materializar las particiones. No se ha medido un requisito mínimo de RAM. Un entorno con versiones diferentes puede requerir reentrenamiento y no garantiza cifras idénticas.

## 5. Probar API y panel de redes

Terminal 1:

```powershell
.venv-pruebas/Scripts/python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/
Invoke-RestMethod 'http://127.0.0.1:8000/api/graphs/summary?limit=1000'
Invoke-RestMethod 'http://127.0.0.1:8000/api/graphs/top?top_n=5'
.venv-pruebas/Scripts/python.exe -m streamlit run dashboard/app.py
```

Abrir Swagger en `http://127.0.0.1:8000/docs` y panel en `http://localhost:8501`. Usar una cuenta devuelta por el ranking para consultar cuenta/subgrafo. Confirmar respuesta de error para una cuenta inexistente. La caché actual respeta el límite solicitado; usar el mismo `limit` en resumen, ranking, cuenta, subgrafo y patrones para comparar el mismo universo.

En redes, comprobar KPIs, ranking, subgrafo y filtros de patrones. El verificador integral consulta también `/api/graphs/evaluation?limit=10000` y comprueba que red y referencia operen con el mismo presupuesto de cuentas.

## Qué compartir por Git y cómo trabajar en equipo

Se comparten `pyproject.toml`, `requirements/common.txt`, el script de instalación,
esta guía y `.github/workflows/tests.yml`. El workflow ejecuta instalación,
`pip check` y pruebas con fixtures pequeños en Windows/Python 3.12: no descarga
los CSV de LFS. No valida la aplicación visual ni el procesamiento completo.
Los mismos pasos se ejecutaron localmente (instalación, `pip check`, suite completa) antes de publicar la rama.

Cada integrante trabaja en una rama y abre un PR a `main`; otra persona revisa
su entrega. Antes de integrar, exigir pruebas de CI aprobadas. El equipo debe
configurar esa protección en GitHub si desea hacerla obligatoria.

Después de integrar estos archivos en `main`, cada integrante ejecuta:

```powershell
git switch main
git pull --ff-only origin main
git lfs pull
powershell -ExecutionPolicy Bypass -File scripts/setup_env.ps1
```

Si hay cambios locales sin guardar, resolverlos antes de cambiar de rama o
actualizar. El script no descarga LFS ni genera Silver/Gold ni entrena modelos;
seguir las secciones anteriores para probar esos recorridos.

El lock `requirements/lock-py312-windows.txt` ya procede de un entorno nuevo
validado con `pip check`, instalación local sin dependencias adicionales y
285 pruebas; la suite final, con la prueba adicional de conservación de logs,
pasó 286. Conserva los 83 paquetes exactos y excluye rutas editables.
El historial de la preparación del lock está en el [registro GER-01](historial/ger-01-reproduccion.md).
