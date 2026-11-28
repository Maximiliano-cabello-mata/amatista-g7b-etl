#!/usr/bin/env bash
# [REVISION 2026-11-27] Crea la cuenta de almacenamiento y el contenedor del lago, y genera la SAS AZURE_LAGO_URL.
# Crea el lago de datos de G7B en Azure. Se corre en Azure Cloud Shell (Bash),
# que ya trae la CLI de Azure y la sesión iniciada: portal.azure.com › icono >_ .
#
#   bash crear_lago.sh                       # prueba regiones cercanas hasta dar con una permitida
#   UBICACION=southcentralus bash crear_lago.sh   # solo esa región
#
# Se puede correr más de una vez: lo que ya existe se deja como está.
# Al final imprime AZURE_LAGO_URL. Cópiala a Doppler y a los secretos de
# GitHub. No la pegues en ningún chat ni la subas a Git.
set -euo pipefail
trap 'echo "ERROR: el script se detuvo en la línea $LINENO. Copia el mensaje de arriba (sin llaves) para revisarlo." >&2' ERR

GRUPO="${GRUPO:-g7b}"
# Azure for Students solo permite algunas regiones (distintas en cada cuenta); se prueban en orden.
REGIONES="${UBICACION:-mexicocentral southcentralus centralus eastus2 eastus westus3 westus2 canadacentral brazilsouth}"
CONTENEDOR="lago"
AQUI="$(cd "$(dirname "$0")" && pwd)"

echo "== Suscripción activa"
az account show --query "{nombre:name, id:id}" -o table

if [ -z "${CUENTA:-}" ]; then
  # Reusar la cuenta del grupo si ya existe; si no, crear un nombre nuevo (único en todo Azure).
  CUENTA="$(az storage account list -g "$GRUPO" --query "[?tags.proyecto=='g7b'].name | [0]" -o tsv 2>/dev/null || true)"
  if [ -z "$CUENTA" ]; then
    # Sin tuberías: con pipefail, "tr ... | head" termina el script en silencio.
    CUENTA="g7blago$(printf '%04x%04x' "$RANDOM" "$RANDOM")"
  fi
fi
echo "== Cuenta de almacenamiento: $CUENTA (grupo $GRUPO)"

echo "== Servicio de almacenamiento registrado en la suscripción (las nuevas no lo traen)"
if [ "$(az provider show -n Microsoft.Storage --query registrationState -o tsv 2>/dev/null)" != "Registered" ]; then
  az provider register --namespace Microsoft.Storage --wait -o none
fi

echo "== Grupo de recursos"
if [ "$(az group exists -n "$GRUPO")" != "true" ]; then
  az group create -n "$GRUPO" -l "${REGIONES%% *}" --tags proyecto=g7b -o none
fi

echo "== Cuenta de almacenamiento (LRS, privada, solo HTTPS, TLS 1.2)"
if ! az storage account show -n "$CUENTA" -g "$GRUPO" -o none 2>/dev/null; then
  CREADA=""
  for REGION in $REGIONES; do
    echo "   probando la región $REGION..."
    if SALIDA="$(az storage account create -n "$CUENTA" -g "$GRUPO" -l "$REGION" \
        --sku Standard_LRS --kind StorageV2 --access-tier Hot \
        --allow-blob-public-access false --min-tls-version TLS1_2 --https-only true \
        --tags proyecto=g7b capa=lago -o none 2>&1)"; then
      CREADA="$REGION"
      break
    fi
    if printf '%s' "$SALIDA" | grep -q "Disallowed"; then
      echo "   $REGION no está permitida en tu suscripción"
      continue
    fi
    printf '%s\n' "$SALIDA" >&2
    exit 1
  done
  if [ -z "$CREADA" ]; then
    echo "Ninguna de estas regiones está permitida: $REGIONES" >&2
    echo "Prueba otra con: UBICACION=<region> bash crear_lago.sh  (az account list-locations -o table las lista)" >&2
    exit 1
  fi
  echo "   creada en $CREADA"
fi

echo "== Papelera de 7 días para archivos y contenedores borrados"
az storage account blob-service-properties update -n "$CUENTA" -g "$GRUPO" \
  --enable-delete-retention true --delete-retention-days 7 \
  --enable-container-delete-retention true --container-delete-retention-days 7 -o none

CLAVE="$(az storage account keys list -n "$CUENTA" -g "$GRUPO" --query '[0].value' -o tsv)"

echo "== Contenedor '$CONTENEDOR' (sin acceso público)"
az storage container create -n "$CONTENEDOR" --account-name "$CUENTA" --account-key "$CLAVE" \
  --public-access off -o none

echo "== Ciclo de vida: bronce pasa a Cool a los 30 días; tmp se borra a los 7"
az storage account management-policy create --account-name "$CUENTA" -g "$GRUPO" \
  --policy @"$AQUI/politica_ciclo.json" -o none

echo "== Firma de acceso (SAS) del contenedor: leer, agregar, crear, escribir y listar; sin borrar; vence en 1 año"
# [REVISION-SEGURIDAD] SAS de 1 ano con permisos de escritura (racwl): conviene vencimiento corto y rotacion.
EXPIRA="$(date -u -d '+1 year' '+%Y-%m-%dT%H:%MZ')"
SAS="$(az storage container generate-sas -n "$CONTENEDOR" --account-name "$CUENTA" --account-key "$CLAVE" \
  --permissions racwl --expiry "$EXPIRA" --https-only -o tsv)"

echo
echo "Listo. Guarda este valor como secreto AZURE_LAGO_URL (Doppler y GitHub). Vence el $EXPIRA."
echo
# [REVISION-SEGURIDAD] La SAS se imprime en la terminal (queda en el historial/scrollback de Cloud Shell).
echo "AZURE_LAGO_URL=https://${CUENTA}.blob.core.windows.net/${CONTENEDOR}?${SAS}"
echo
echo "Siguiente: crear el presupuesto con avisos en el portal (infra/azure/LEEME.md, paso 4)."
