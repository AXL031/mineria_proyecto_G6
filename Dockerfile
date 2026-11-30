# Imagen única para la API (FastAPI) y el panel (Streamlit) de BankShield Analytics.
# El servicio se elige con BANKSHIELD_SERVICE=api|dashboard (ver deployment/entrypoint.sh).
# Los datos y modelos NO se incluyen en Git: se copian desde deploy/bundle/
# (scripts/build_deploy_bundle.py) o se montan como volumen en /app/runtime.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=2 \
    OPENBLAS_NUM_THREADS=2 \
    MKL_NUM_THREADS=2 \
    BANKSHIELD_GRAPH_SAMPLE=10000 \
    BANKSHIELD_SERVICE=api

WORKDIR /app

COPY requirements/deploy.txt requirements/deploy.txt
RUN pip install --timeout 120 -r requirements/deploy.txt

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-deps -e .

COPY api ./api
COPY dashboard ./dashboard
COPY .streamlit ./.streamlit
COPY configs ./configs
COPY scripts ./scripts
COPY deployment ./deployment
# Reportes de cierre versionados (JSON pequeños) y paquete de demo opcional.
COPY artifacts/reports/insights ./artifacts/reports/insights
COPY deploy/bundle/ ./

RUN chmod +x deployment/entrypoint.sh \
    && useradd --create-home --uid 1000 bankshield \
    && mkdir -p artifacts/logs \
    && chown -R bankshield /app/artifacts
USER bankshield

EXPOSE 8000 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
    CMD python -c "import os,urllib.request;p=os.environ.get('PORT') or ('8000' if os.environ.get('BANKSHIELD_SERVICE','api')=='api' else '8501');u='/' if os.environ.get('BANKSHIELD_SERVICE','api')=='api' else '/_stcore/health';urllib.request.urlopen(f'http://127.0.0.1:{p}{u}',timeout=4)"

ENTRYPOINT ["deployment/entrypoint.sh"]
