#!/usr/bin/env bash
# Delete the dataset, the service accounts and the local credentials files.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env

read -r -p "Delete thelook_frozen and 2 service accounts in $GCP_PROJECT_ID? (yes/no) " ANSWER
[ "$ANSWER" = "yes" ] || exit 0

bq --project_id "$GCP_PROJECT_ID" rm -r -f --dataset thelook_frozen
for ACCOUNT in cube-reader sql-agent-reader; do
  EMAIL="$ACCOUNT@$GCP_PROJECT_ID.iam.gserviceaccount.com"
  gcloud projects remove-iam-policy-binding "$GCP_PROJECT_ID" --condition=None --quiet \
    --member "serviceAccount:$EMAIL" --role roles/bigquery.jobUser >/dev/null
  gcloud iam service-accounts delete "$EMAIL" --project "$GCP_PROJECT_ID" --quiet
done
rm -f credentials/cube/adc.json credentials/sql_agent/adc.json
