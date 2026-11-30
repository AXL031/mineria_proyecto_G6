#!/bin/sh
# Arranca la API o el panel según BANKSHIELD_SERVICE. Railway/Render inyectan $PORT.
set -e

# Si se montó un volumen con artefactos en /app/runtime, se enlaza sobre la app.
if [ -d /app/runtime ]; then
    for dir in artifacts data; do
        if [ -d "/app/runtime/$dir" ]; then
            cp -rn "/app/runtime/$dir/." "/app/$dir/" 2>/dev/null || true
        fi
    done
fi

# El modelo de fraude de la demo es el entrenado sobre Silver.
if [ -z "$BANKSHIELD_FRAUD_MODEL" ] && [ -f /app/artifacts/models/fraud-silver/model.joblib ]; then
    export BANKSHIELD_FRAUD_MODEL=/app/artifacts/models/fraud-silver/model.joblib
fi

case "${BANKSHIELD_SERVICE:-api}" in
    api)
        exec uvicorn api.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers "${WEB_CONCURRENCY:-1}" --proxy-headers
        ;;
    dashboard)
        : "${BANKSHIELD_API_URL:?Defina BANKSHIELD_API_URL con la URL pública o interna de la API}"
        exec streamlit run dashboard/app.py --server.address 0.0.0.0 --server.port "${PORT:-8501}" \
            --server.headless true --browser.gatherUsageStats false
        ;;
    *)
        echo "BANKSHIELD_SERVICE debe ser 'api' o 'dashboard'" >&2
        exit 2
        ;;
esac
