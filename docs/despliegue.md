# Despliegue de BankShield Analytics

## Qué hay que desplegar

| Componente | Tecnología | Tipo de proceso |
| --- | --- | --- |
| API | FastAPI + Uvicorn | Servidor Python persistente (puerto `$PORT`) |
| Panel | Streamlit | Servidor Python persistente con WebSocket (puerto `$PORT`) |
| Artefactos | Modelos `.joblib`, JSON, Parquet pequeños | Archivos de solo lectura (~decenas de MB) |
| Auditoría | `artifacts/logs/audit.jsonl` | Escritura; conviene un volumen persistente |

El panel **no es un sitio estático**: Streamlit es un servidor Python que mantiene una conexión
WebSocket por usuario. Por eso Vercel (funciones serverless con límite de tiempo y sin WebSocket
persistente) no sirve para el panel. Vercel solo tendría sentido si se reescribiera el frontend
en React/Next.js consumiendo la API, lo que no es necesario para la entrega.

## Opción recomendada: Railway (dos servicios, una imagen)

1. Preparar artefactos en una PC con los datos (`git lfs pull`, `prepare_demo.py --scope full`,
   `build_insights.py`).
2. Empaquetarlos: `python scripts/build_deploy_bundle.py`. Crea `deploy/bundle/` (no versionado).
   Si falta un artefacto necesario, el comando devuelve un error y conserva el paquete anterior.
3. Construir la imagen en esa PC y publicarla en un registro, porque el paquete no está en Git:
   `docker build -t ghcr.io/<usuario>/bankshield:demo .` y `docker push ghcr.io/<usuario>/bankshield:demo`.
   En Railway, crear el servicio con *Deploy from Docker image*. (Desplegar desde GitHub construiría
   la imagen sin `deploy/bundle/`: la API respondería 503 en los módulos con artefactos.)
4. Crear dos servicios con la misma imagen:
   - **api**: `BANKSHIELD_SERVICE=api`. Railway asigna `$PORT`. Opcional: volumen en
     `/app/artifacts/logs` para conservar la auditoría.
   - **dashboard**: `BANKSHIELD_SERVICE=dashboard` y `BANKSHIELD_API_URL=http://api.railway.internal:<puerto>`
     (red privada) o la URL pública de la API.
5. Generar dominio público solo para el panel (y para la API si se quiere mostrar `/docs`).

Recursos orientativos: 1 GB de RAM por servicio es suficiente (los modelos ocupan < 15 MB y las
consultas no entrenan). El plan gratuito/hobby de Railway alcanza para la demo.

## Alternativas equivalentes

- **Render**: dos *Web Services* con el mismo Dockerfile y las mismas variables.
- **Fly.io**: dos apps o una app con dos procesos (`[processes]`).
- **Streamlit Community Cloud** para el panel + Railway/Render para la API: válido, pero el panel
  necesita `BANKSHIELD_API_URL` público y el repositorio sin LFS pesado.
- **Docker local**: `python scripts/build_deploy_bundle.py && docker compose up --build`
  (API en `:8000`, panel en `:8501`).

## Lo que no hace falta

- Base de datos: la API lee artefactos preparados offline (decisión documentada en el plan).
  PostgreSQL solo sería necesario si se quisiera persistir predicciones o auditoría de forma
  centralizada; el JSONL con volumen cubre la demo.
- GPU: ningún modelo la usa.

## Variables de entorno

| Variable | Servicio | Uso |
| --- | --- | --- |
| `BANKSHIELD_SERVICE` | ambos | `api` o `dashboard` |
| `PORT` | ambos | Lo inyecta la plataforma |
| `BANKSHIELD_API_URL` | dashboard | URL de la API |
| `BANKSHIELD_FRAUD_MODEL` | api | Por defecto `artifacts/models/fraud-silver/model.joblib` |
| `BANKSHIELD_AUDIT_LOG` | api | Ruta del JSONL de auditoría; `off` para desactivarla |
| `BANKSHIELD_GRAPH_SAMPLE` | api | Filas de PaySim para la página de redes (10 000) |
