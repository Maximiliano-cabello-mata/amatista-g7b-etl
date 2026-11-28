#!/usr/bin/env bash
# [REVISION 2026-11-27] Envoltorio: ejecuta revisar_operacion.py (solo lectura).
# Una revision, sin iniciar Jobs ni modificar Azure. No depende del directorio actual.
set -euo pipefail
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/revisar_operacion.py" "$@"
