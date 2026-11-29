# Pruebas

`unit/` comprobará reglas y transformaciones aisladas; `integration/` comprobará recorridos completos con muestras pequeñas y permitidas.

Las pruebas unitarias están en `unit/`; el recorrido integral se verifica con `scripts/verify_demo.py --profile full` y con las pruebas de páginas (AppTest) contra la API real. Consultar la [guía de pruebas y reproducción](../docs/pruebas-reproduccion.md) para instalar el entorno completo con `scripts/setup_env.ps1` (incluido `httpx` para TestClient), ejecutar la suite y probar scripts, API y panel. `.github/workflows/tests.yml` ejecuta estas pruebas en cada push y PR usando Windows/Python 3.12.
