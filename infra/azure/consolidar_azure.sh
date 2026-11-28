#!/usr/bin/env bash
# [REVISION 2026-11-27] Envoltorio: ejecuta consolidar_azure.py (solo lectura / what-if).
# Solo lectura o what-if. No hay modo aplicar ni llamadas job start.
set -euo pipefail
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/consolidar_azure.py" "$@"
