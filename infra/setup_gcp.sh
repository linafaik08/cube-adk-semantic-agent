#!/usr/bin/env bash
# Create the dataset, the service accounts and the credentials files.
# You can run this script again. It does not replace the tables or the accounts.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env

DATASET=thelook_frozen
USER_EMAIL=$(gcloud config get-value account 2>/dev/null)
USER_ADC="${CLOUDSDK_CONFIG:-$HOME/.config/gcloud}/application_default_credentials.json"
[ -f "$USER_ADC" ] || { echo "Run first: gcloud auth application-default login"; exit 1; }

echo "1. Enable the APIs"
gcloud services enable bigquery.googleapis.com iamcredentials.googleapis.com --project "$GCP_PROJECT_ID"

echo "2. Copy the TheLook tables"
bq --project_id "$GCP_PROJECT_ID" --location US query --use_legacy_sql=false < infra/freeze_thelook.sql

echo "3. Create one service account for each component"
for NAME in cube sql_agent; do
  ACCOUNT="${NAME/_/-}-reader"
  EMAIL="$ACCOUNT@$GCP_PROJECT_ID.iam.gserviceaccount.com"

  if ! gcloud iam service-accounts describe "$EMAIL" --project "$GCP_PROJECT_ID" >/dev/null 2>&1; then
    gcloud iam service-accounts create "$ACCOUNT" --project "$GCP_PROJECT_ID"
    # Google Cloud needs some seconds before you can use a new account.
    sleep 10
  fi

  # Permission to run queries, and to read this dataset only.
  gcloud projects add-iam-policy-binding "$GCP_PROJECT_ID" --condition=None --quiet \
    --member "serviceAccount:$EMAIL" --role roles/bigquery.jobUser >/dev/null
  bq --project_id "$GCP_PROJECT_ID" --location US query --use_legacy_sql=false \
    "GRANT \`roles/bigquery.dataViewer\` ON SCHEMA $DATASET TO 'serviceAccount:$EMAIL'"

  # Permission for you to use this account without a key.
  gcloud iam service-accounts add-iam-policy-binding "$EMAIL" --project "$GCP_PROJECT_ID" --quiet \
    --member "user:$USER_EMAIL" --role roles/iam.serviceAccountTokenCreator >/dev/null

  python3 infra/write_credentials.py "$USER_ADC" "$EMAIL" "credentials/$NAME/adc.json"
done

echo "Setup is complete."
