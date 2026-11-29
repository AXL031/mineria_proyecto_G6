# Inventario de datasets locales

> Ver también el [diccionario consolidado](diccionario-datos.md) y la [matriz de entregables](matriz-entregables.md).

Estos archivos fueron aportados por el equipo y se guardan en `data/bronze/` sin modificar su contenido. **Se versionan mediante Git LFS**, que almacena referencias pequeñas en Git y el contenido en el almacenamiento LFS del remoto. Fuentes y licencias en la tabla de abajo.

| Dominio | Archivo local | Tamaño (bytes) | SHA-256 |
| --- | --- | ---: | --- |
| Transacciones | `data/bronze/transactions/PS_20174392719_1491204439457_log.csv` | 493534783 | `16910F90577B0D981BF8FF289714510BB89BC71BFF7D3F220F024E287E4EEA6B` |
| Crédito | `data/bronze/credit/credit_risk_dataset.csv` | 1804682 | `CE3C6D2167717BF1627D1C0C81CBCCD28323CD4AA7B96D542599366D5FF6AAC8` |
| Reclamos | `data/bronze/complaints/consumer_complaints.csv` | 175385569 | `DF219BBCF0E8233F33EB83454EF9B3451ADF471DB29618ACFB36D2DACC40ED3F` |

## Esquemas observados en la cabecera

### Transacciones

`step`, `type`, `amount`, `nameOrig`, `oldbalanceOrg`, `newbalanceOrig`, `nameDest`, `oldbalanceDest`, `newbalanceDest`, `isFraud`, `isFlaggedFraud`.

La estructura coincide con el formato conocido como PaySim y permite explorar transacciones y relaciones origen → destino. `step` es un paso de simulación, no una fecha calendario. La etiqueta `isFraud` requiere verificar su distribución antes de definir evaluación. No usar `isFlaggedFraud` como predictor sin comprobar su origen y disponibilidad al momento de la operación.

**Fuente confirmada.** El tamaño local, 493,534,783 bytes, coincide exactamente con el dataset público *Synthetic Financial Datasets For Fraud Detection* de Kaggle (`ealaxi/paysim1`, versión 2; autor Edgar Lopez-Rojas; licencia CC BY-SA 4.0; última actualización 2017-04-03). El equipo documentó además la publicación, el proyecto de los autores y el artículo de referencia en [fuente y diccionario de PaySim](pronosticos/fuente-paysim.md). La huella `16910F90…EEA6B` coincide entre `configs/transactions.json`, los reportes de calidad y los contratos. Todos los resultados citan PaySim (Lopez-Rojas, Elmir y Axelsson, EMSS 2016) y su licencia CC BY-SA 4.0.

PaySim advierte en su descripción que las transacciones fraudulentas se cancelan en la simulación, por lo que las columnas de saldo (`oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest`, `newbalanceDest`) no son una fuente fiable para detectar fraude. Nuestro modelo de fraude y la tabla D1 usan `oldbalanceOrg`; esa limitación debe declararse junto a sus métricas.

### Crédito

`person_age`, `person_income`, `person_home_ownership`, `person_emp_length`, `loan_intent`, `loan_grade`, `loan_amnt`, `loan_int_rate`, `loan_status`, `loan_percent_income`, `cb_person_default_on_file`, `cb_person_cred_hist_length`.

Este archivo **no tiene el esquema de Home Credit**. El [perfil](credito/perfil-credito.md) y el [contrato de variables](credito/contrato-variables.md) documentan su uso. Tampoco contiene una clave de cliente o fecha en su cabecera. El publicador (Kaggle `laotse/credit-risk-dataset`) y su copia en OpenML (CC0: dominio público) definen `loan_status` = 0 sin impago y 1 impago. `loan_grade` y `loan_int_rate` las fija el prestamista tras evaluar el riesgo, por lo que el modelo principal las excluye.

### Reclamos

`date_received`, `product`, `sub_product`, `issue`, `sub_issue`, `consumer_complaint_narrative`, `company_public_response`, `company`, `state`, `zipcode`, `tags`, `consumer_consent_provided`, `submitted_via`, `date_sent_to_company`, `company_response_to_consumer`, `timely_response`, `consumer_disputed?`, `complaint_id`.

El archivo incluye una columna de texto, pero la primera fila observada la tiene vacía. Antes del módulo NLP hay que medir cobertura, longitud y condiciones de uso de las narrativas. `complaint_id` identifica reclamos; no une este archivo con los otros dos.

## Reglas para el equipo

### Fuentes y licencias

| Copia | Fuente | Licencia / condiciones |
| --- | --- | --- |
| PaySim | [Kaggle ealaxi/paysim1](https://www.kaggle.com/datasets/ealaxi/paysim1), versión 2; [simulador PaySim](https://github.com/EdgarLopezPhD/PaySim). Tamaño idéntico al publicado (493,534,783 bytes). | CC BY-SA 4.0: citar a los autores y compartir derivados con la misma licencia. Datos sintéticos. |
| Crédito | [Kaggle laotse/credit-risk-dataset](https://www.kaggle.com/datasets/laotse/credit-risk-dataset); copia equivalente en [OpenML 43454](https://api.openml.org/d/43454). | CC0 (dominio público) en OpenML. `loan_status`: 0 sin impago, 1 impago. |
| Reclamos | [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/), [campos oficiales](https://cfpb.github.io/api/ccdb/fields.html). Copia histórica 2011–2016. | Datos públicos del gobierno de EE. UU., desidentificados por la CFPB; narrativas publicadas con consentimiento. No son una muestra representativa de todos los consumidores. |

Las tres fuentes son independientes: no se unen clientes entre dominios. Los resultados no constituyen ahorro económico, causalidad ni validación bancaria real.

1. Mantener los originales inmutables en Bronze. Cualquier limpieza va a Silver.
2. Mantener la tabla de fuentes y licencias al día si se reemplaza alguna copia.
3. Usar las huellas SHA-256 para verificar que todos procesan la misma versión.
4. Instalar Git LFS antes de clonar. Si el clon solo muestra referencias LFS, ejecutar `git lfs pull` para descargar los CSV completos.
5. Evitar reemplazar los CSV por versiones editadas: cada versión nueva cuenta como un archivo completo para el almacenamiento LFS.
