#!/usr/bin/env sh
# Restaura los datos de demostración de SIGPA (semilla 2026).
set -e
cd "$(dirname "$0")/backend"
PY=.venv/bin/python
[ -x "$PY" ] || PY=python3
"$PY" -m scripts.generar_datos --reset --csv ../datos
echo "Listo. Contraseña de todas las cuentas: Sigpa2026!"
