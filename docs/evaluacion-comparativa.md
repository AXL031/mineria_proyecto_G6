# Evaluación comparativa por técnica — semana 13

Generación UTC: 2026-11-30T19:43:00.553931+00:00.

Cada comparación se realiza dentro de una tarea. No se comparan MAE, silueta o F1 entre problemas distintos.

| Técnica / partición | Candidato | Población | Métricas | Decisión |
| --- | --- | --- | --- | --- |
| clustering | kmeans | 146629 cuentas, k=2 | silhouette=0.230484; mean_stability_ari=0.728025 | k fijado por silueta KMeans; comparación exploratoria |
| clustering | activity_quantiles | 146629 cuentas, k=2 | silhouette=0.120737; mean_stability_ari=0.993067 | k fijado por silueta KMeans; comparación exploratoria |
| series/transaction_count | naive | mismas cuatro ventanas de 24 steps | mae=1,366.937500; rmse=1,815.357029; smape=128.864123; window_count=4 | Naive conservado por menor MAE |
| series/transaction_count | seasonal_naive | mismas cuatro ventanas de 24 steps | mae=1,455.906250; rmse=2,293.532496; smape=121.432262; window_count=4 | Naive conservado por menor MAE |
| series/transaction_count | holt_winters_level_seasonal | mismas cuatro ventanas de 24 steps | mae=4,674.277627; rmse=6,903.839340; smape=172.076981; window_count=4 | Naive conservado por menor MAE |
| series/transaction_count | holt_winters_additive | mismas cuatro ventanas de 24 steps | mae=4,518.221181; rmse=6,686.276806; smape=172.332471; window_count=4 | Naive conservado por menor MAE |
| series/transaction_count | holt_winters_damped | mismas cuatro ventanas de 24 steps | mae=4,679.151342; rmse=6,866.608750; smape=172.484235; window_count=4 | Naive conservado por menor MAE |
| series/total_amount | naive | mismas cuatro ventanas de 24 steps | mae=215,326,691.225833; rmse=289,394,248.895359; smape=140.148290; window_count=4 | Naive conservado por menor MAE |
| series/total_amount | seasonal_naive | mismas cuatro ventanas de 24 steps | mae=246,284,163.913437; rmse=398,886,099.361508; smape=127.737254; window_count=4 | Naive conservado por menor MAE |
| series/total_amount | holt_winters_level_seasonal | mismas cuatro ventanas de 24 steps | mae=851,973,198.404809; rmse=1,219,633,259.354572; smape=171.243600; window_count=4 | Naive conservado por menor MAE |
| series/total_amount | holt_winters_additive | mismas cuatro ventanas de 24 steps | mae=569,670,181.447849; rmse=834,059,022.380795; smape=173.283344; window_count=4 | Naive conservado por menor MAE |
| series/total_amount | holt_winters_damped | mismas cuatro ventanas de 24 steps | mae=857,356,050.983245; rmse=1,221,793,550.644526; smape=169.615817; window_count=4 | Naive conservado por menor MAE |
| grafos/k=10 | network_indicators | prefijo 10000 filas, universo compartido | account_precision=0.000000; fraud_coverage=0.000000 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| grafos/k=10 | volume_reference | prefijo 10000 filas, universo compartido | account_precision=0.100000; fraud_coverage=0.014706 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| grafos/k=50 | network_indicators | prefijo 10000 filas, universo compartido | account_precision=0.080000; fraud_coverage=0.058824 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| grafos/k=50 | volume_reference | prefijo 10000 filas, universo compartido | account_precision=0.180000; fraud_coverage=0.102941 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| grafos/k=100 | network_indicators | prefijo 10000 filas, universo compartido | account_precision=0.070000; fraud_coverage=0.102941 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| grafos/k=100 | volume_reference | prefijo 10000 filas, universo compartido | account_precision=0.130000; fraud_coverage=0.132353 | Comparación retrospectiva a igual k; sin selección por etiquetas |
| regresion/validation | reference | 324-378 | n=980416; mae=146,063.846494; rmse=624,186.385390; mean_bias=-87,148.847038; r2=0.120778; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/validation | ridge_alpha_1 | 324-378 | n=980416; mae=149,215.237078; rmse=631,834.627479; mean_bias=-109,078.190653; r2=0.099099; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/validation | ridge_alpha_10 | 324-378 | n=980416; mae=149,230.373655; rmse=631,894.745822; mean_bias=-109,131.577967; r2=0.098928; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/validation | hist_gradient_boosting | 324-378 | n=980416; mae=149,182.090034; rmse=631,474.178748; mean_bias=-109,287.510980; r2=0.100127; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/test | reference | 379-718 | n=918321; mae=109,132.801463; rmse=354,622.454951; mean_bias=-43,267.926686; r2=0.201033; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/test | ridge_alpha_1 | 379-718 | n=918321; mae=110,515.417817; rmse=361,486.728554; mean_bias=-64,862.192556; r2=0.169803; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/test | ridge_alpha_10 | 379-718 | n=918321; mae=110,520.681146; rmse=361,532.129050; mean_bias=-64,916.757688; r2=0.169594; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/test | hist_gradient_boosting | 379-718 | n=918321; mae=109,531.020725; rmse=349,728.557298; mean_bias=-64,179.580438; r2=0.222933; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/stress | reference | 719-743 | n=296; mae=1,464,176.436250; rmse=3,044,300.252653; mean_bias=-1,277,497.106081; r2=-0.213831; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/stress | ridge_alpha_1 | 719-743 | n=296; mae=1,474,026.254701; rmse=3,076,672.427439; mean_bias=-1,325,023.577887; r2=-0.239784; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/stress | ridge_alpha_10 | 719-743 | n=296; mae=1,473,998.183285; rmse=3,076,733.600533; mean_bias=-1,325,276.460750; r2=-0.239833; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |
| regresion/stress | hist_gradient_boosting | 719-743 | n=296; mae=1,234,236.478995; rmse=2,669,035.161607; mean_bias=-1,081,751.069237; r2=0.066978; r2_unavailable_reason=N/D | reference elegido solo por MAE validation |

## Asociaciones de semana 10

Reglas seleccionadas: 18; análisis `1131a324085626e45e523fcb9d410b73eaa506ced1a6a464680c5013d1ed0465`.
La búsqueda se hace en train, se filtra en validation y se congelan las reglas para test/stress. No se suman coberturas solapadas.

## Límites para la defensa

- Clustering: k se eligió con KMeans; no es una evaluación externa de categorías bancarias.
- Series: los errores relativos son elevados; ganar a los candidatos no significa precisión suficiente para operación real.
- Grafos: prefijo no aleatorio y evaluación retrospectiva; no es detección predictiva temporal.
- Regresión: stress se mantiene aparte; la referencia ganadora permanece seleccionada.
- Estado y evidencia de cierre en docs/cierre-final.md.
