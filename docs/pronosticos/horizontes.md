# Horizontes de pronóstico: 7/30/60/90 días frente a los datos disponibles

La propuesta pide pronósticos a 7, 30, 60 y 90 días. PaySim cubre 743 steps horarios
(≈ 31 días simulados) y el tramo 719–743 es un cambio de régimen reservado para monitoreo.

| Horizonte pedido | Equivalente | ¿Evaluable con backtesting honesto? | Decisión |
| --- | --- | --- | --- |
| 7 días | 168 steps | Parcialmente: requiere ventanas de prueba de 168 h dentro de 1–718 | Se proyecta de forma descriptiva; la evaluación oficial usa 24 h |
| 30 días | 720 steps | No: igual a toda la historia operativa | No se informa como pronóstico validado |
| 60 / 90 días | 1 440 / 2 160 steps | No: exceden la serie | No se informa |

Criterios:

1. Un horizonte solo se presenta como pronóstico cuando existe al menos una ventana de evaluación
   completa fuera del entrenamiento. Con 718 h operativas el horizonte de 24 h permite cuatro
   ventanas de origen expansivo ([protocolo](protocolo-evaluacion.md)).
2. Extrapolar 60–90 días desde 31 días de una simulación repetiría la estacionalidad horaria sin
   evidencia: sería una cifra sin respaldo.
3. Con una fuente real de varios meses (por ejemplo, ventas diarias), el mismo código de
   `bankshield.models.forecast` admite horizontes diarios cambiando `horizon` y la agregación en
   `configs/forecast.json`.

Por eso el panel muestra la proyección de 24 h con su backtesting y el monitoreo del tramo final,
y este documento justifica la omisión de los horizontes largos.
