# Protocolo de evaluación de pronósticos

## Propósito

Este protocolo define el primer experimento reproducible del módulo de
pronósticos. El objetivo es comparar dos modelos de referencia sobre las mismas
ventanas temporales y determinar cuál pronostica mejor el volumen y el monto de
las transacciones de PaySim.

La configuración versionable del experimento se encuentra en
`configs/forecast.json`, bajo la clave `evaluation`. Este documento explica las
decisiones y las reglas que deberá respetar la implementación.

## Entrada y objetivos

- Entrada Gold: `data/gold/forecast/transactions_hourly.parquet`.
- Grano: una fila por `step`, equivalente a una hora de la simulación PaySim.
- Objetivo principal: `transaction_count`.
- Objetivo secundario: `total_amount`.
- Horizonte de cada evaluación: 24 steps consecutivos.

Cada objetivo se evaluará por separado. Las columnas `fraud_count` y
`fraud_rate` no se utilizarán como predictores de un valor del mismo step.

## Periodos del experimento

Los límites indicados son inclusivos.

| Uso | Steps | Observaciones | Regla |
| --- | ---: | ---: | --- |
| Periodo operativo | 1–718 | 718 | Único periodo permitido para seleccionar la línea base. |
| Tramo reservado para monitoreo | 719–743 | 25 | Excluido del ajuste, backtesting y selección inicial. |

El tramo 719–743 contiene únicamente operaciones fraudulentas y presenta una
reducción marcada de actividad. Se conserva para demostrar posteriormente el
monitoreo de cambios, no para medir el desempeño operativo inicial.

## Modelos de referencia

Se compararán estos modelos sobre exactamente los mismos objetivos y ventanas:

1. **Naive:** para todos los steps del horizonte, repite el último valor
   disponible al finalizar el entrenamiento.
2. **Naive estacional:** para cada step del horizonte, utiliza el valor observado
   24 steps antes. El rezago 24 se justifica por la periodicidad horaria simulada
   y por la autocorrelación observada en la exploración.

La autocorrelación de rezago 24 fue 0.8019 para `transaction_count` y 0.7174
para `total_amount`. Estos valores justifican evaluar el modelo estacional, pero
no demuestran por sí solos que será el ganador.

## Ventanas de backtesting

Se aplicará un esquema de origen expansivo: cada ventana conserva el inicio del
entrenamiento en el step 1 e incorpora más historia. El horizonte de prueba
siempre contiene 24 steps.

| Ventana | Entrenamiento | Evaluación | Tamaño de evaluación |
| --- | ---: | ---: | ---: |
| W01 | 1–622 | 623–646 | 24 |
| W02 | 1–646 | 647–670 | 24 |
| W03 | 1–670 | 671–694 | 24 |
| W04 | 1–694 | 695–718 | 24 |

Para toda ventana debe cumplirse que el último step de entrenamiento sea
estrictamente anterior al primer step de evaluación. No se permite mezclar
aleatoriamente las observaciones ni calcular una predicción pasada con datos de
un step futuro.

## Métricas

### MAE — métrica principal

El error absoluto medio conserva la unidad del objetivo y permite interpretar
el error típico sin elevarlo al cuadrado:

```text
MAE = promedio(|real - pronóstico|)
```

Será el primer criterio de comparación entre modelos.

### RMSE — métrica complementaria

La raíz del error cuadrático medio penaliza en mayor medida los errores grandes:

```text
RMSE = raíz(promedio((real - pronóstico)²))
```

### sMAPE — métrica complementaria relativa

Se utilizará la versión porcentual simétrica:

```text
sMAPE = promedio(200 × |real - pronóstico| / (|real| + |pronóstico|))
```

Cuando el valor real y el pronóstico sean ambos cero, la contribución de esa
observación se definirá como cero para evitar una división indefinida. El
resultado se reportará en porcentaje, con un rango entre 0 y 200.

Las métricas se calcularán por modelo, objetivo y ventana. También se reportará
el promedio de las cuatro ventanas para cada combinación de modelo y objetivo.

## Registro del experimento y artefactos

- Identificador: `forecast-baselines-v1`.
- Configuración: `configs/forecast.json`.
- Reporte estructurado local: `artifacts/reports/forecast_baselines.json`.
- Resultados interpretados y versionados:
  `docs/pronosticos/resultados-baselines.md`.

El reporte JSON deberá incluir, como mínimo, el identificador del experimento,
la entrada utilizada, los objetivos, modelos, ventanas, parámetros, métricas por
ventana y métricas agregadas. La fecha de ejecución y las versiones relevantes
del entorno deberán registrarse al ejecutar el experimento.

La ruta `artifacts/` contiene resultados derivados locales y permanece fuera de
Git. La configuración, el código, las pruebas y la documentación sí se
versionan.

## Criterio para elegir la línea base

Se elegirá una línea base independiente para cada objetivo. Ganará el modelo con
menor MAE promedio siempre que su comportamiento sea estable entre las cuatro
ventanas. RMSE y sMAPE ayudarán a identificar errores extremos o mejoras que
dependan de la escala.

Si las métricas discrepan o la diferencia de MAE es pequeña e inestable, se
documentará el empate práctico en lugar de afirmar una superioridad no
sustentada. La elección no dependerá de que un modelo sea más complejo.

## Alcance y limitaciones

- PaySim contiene transacciones simuladas; los resultados no representan el
  tráfico real de una institución bancaria.
- Los 718 steps operativos cubren aproximadamente un mes simulado, por lo que la
  evidencia sobre ciclos largos es limitada.
- Los montos no tienen una moneda identificada.
- Este primer experimento compara líneas base; todavía no evalúa Holt-Winters ni
  implementa monitoreo en producción.
- El tramo reservado permitirá demostrar detección de cambios históricos, pero
  no sustituye la llegada de lotes futuros para un monitoreo real.

## Extensión con modelo principal

El experimento posterior `forecast-holt-winters-v1` conserva sin cambios los
objetivos, ventanas, horizonte y métricas de este protocolo. Solo amplía los
modelos comparados con tres configuraciones Holt-Winters. Su configuración está
en `model_evaluation` dentro de `configs/forecast.json` y sus resultados se
documentan en [la comparación del modelo principal](resultados-holt-winters.md).

## Experimento ARIMA para la propuesta del curso

`forecast-arima-v1` añade **ARIMA(1, 1, 1)**, un modelo de la lista de la
sección 9 de la propuesta. El orden se fijó antes de evaluar las ventanas.
El modelo se ajusta por objetivo y ventana sobre el historial de entrenamiento.
Para el ajuste se divide por el máximo valor absoluto de ese historial. La
predicción vuelve a la escala original y se limita inferiormente a cero.

La comparación conserva las cuatro ventanas de 24 pasos sobre el Gold de
PaySim. El tramo 719–743 se reserva para el monitoreo histórico.

| Modelo | MAE de cantidad (transacciones por hora simulada) | MAE de monto (unidades simuladas por hora) |
| --- | ---: | ---: |
| Naive | **1 366,94** | **215 326 691,23** |
| Naive estacional | 1 455,91 | 246 284 163,91 |
| Holt-Winters aditivo | 4 518,22 | 569 670 181,45 |
| ARIMA(1, 1, 1) | 1 664,40 | 266 365 189,57 |

Naive obtiene el menor MAE para ambos objetivos en estas ventanas. La
comparación evalúa un orden ARIMA específico sobre horas simuladas de PaySim.

Para reproducir la comparación desde la raíz con el Gold temporal preparado:

```powershell
.\.venv-pruebas\Scripts\python.exe scripts/evaluate_forecast_models.py --include-arima
```

El reporte `artifacts/reports/forecast_arima.json` registra las métricas MAE,
RMSE y sMAPE por ventana, las versiones y la huella del Gold usado.

## Comparación ampliada de la familia ARIMA

La evaluación ampliada incorpora dos órdenes ARIMA adicionales, ARIMAX,
dos variantes SARIMA y SARIMAX. Las variantes estacionales usan un periodo
de 24 horas simuladas. ARIMAX y SARIMAX reciben el seno y el coseno de esa
fase horaria. Ambos valores se conocen al emitir el pronóstico. Cuando el
ajuste por L-BFGS no converge, se vuelve a ajustar con Powell y se exige
convergencia antes de calcular métricas.

Se conservan las cuatro ventanas originales (evaluación en 623–718). Como
comprobación de sensibilidad, se aplican los mismos candidatos a seis ventanas
anteriores de 24 horas, con evaluación en 467–610. Los primeros cortes de
entrenamiento de cada grupo están separados por 12 horas en el ciclo diario.
Ambas comparaciones son retrospectivas sobre una sola serie simulada.

```powershell
.\.venv-pruebas\Scripts\python.exe scripts/evaluate_forecast_models.py --extended
.\.venv-pruebas\Scripts\python.exe scripts/evaluate_forecast_models.py --extended --alternate-origins
```

Los reportes son `artifacts/reports/forecast_extended.json` y
`artifacts/reports/forecast_extended_alternate_origins.json`.

| Modelo | Cantidad, 4 ventanas | Monto, 4 ventanas (millones) | Cantidad, 6 ventanas | Monto, 6 ventanas (millones) |
| --- | ---: | ---: | ---: | ---: |
| Naive | **1 366,94** | **215,33** | 3 116,66 | 649,67 |
| Naive estacional | 1 455,91 | 246,28 | **1 807,38** | **301,70** |
| Holt-Winters aditivo | 4 518,22 | 569,67 | 2 435,87 | 334,96 |
| ARIMA(1, 1, 1) | 1 664,40 | 266,37 | 3 988,98 | 761,40 |
| ARIMA(1, 1, 0) | 1 611,34 | 229,92 | 4 240,95 | 770,65 |
| ARIMA(0, 1, 1) | 1 678,65 | 249,20 | 3 955,65 | 834,67 |
| ARIMAX(1, 1, 0) con ciclo | 3 985,19 | 882,74 | 4 276,92 | 708,09 |
| SARIMA(1, 1, 0)(1, 0, 0, 24) | 1 501,49 | 229,91 | 2 728,29 | 602,05 |
| SARIMA(1, 1, 0)(0, 1, 0, 24) | 1 579,14 | 267,00 | 2 594,62 | 513,84 |
| SARIMAX(1, 1, 0)(1, 0, 0, 24) con ciclo | 1 820,45 | 648,14 | 2 567,94 | 560,89 |

Los valores son MAE medio por grupo de ventanas. El JSON incluye las dos
variantes restantes de Holt-Winters y las métricas por ventana.
Naive logró el menor MAE medio en las cuatro ventanas originales. En las seis
anteriores, Naive estacional redujo su MAE un 42,01 % en cantidad y un 53,56 %
en monto. SARIMA(1, 1, 0)(1, 0, 0, 24) fue el mejor candidato de la familia
ARIMA en las ventanas originales para ambos objetivos. Las dos comparaciones
usan distintos periodos y fases horarias, de modo que no aíslan el efecto de
cambiar la hora de arranque.
