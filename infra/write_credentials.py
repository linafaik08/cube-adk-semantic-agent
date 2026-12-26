"""Write a credentials file that uses a service account without a key.

Usage: python3 write_credentials.py USER_ADC_FILE SERVICE_ACCOUNT_EMAIL OUTPUT_FILE
"""

import json
import os
import sys
from pathlib import Path

user_adc_file, service_account, output_file = sys.argv[1:]

source = json.loads(Path(user_adc_file).read_text())
if source.get("type") != "authorized_user":
    sys.exit("Run first: gcloud auth application-default login")

credentials = {
    "type": "impersonated_service_account",
    "service_account_impersonation_url": (
        "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/"
        f"{service_account}:generateAccessToken"
    ),
    "delegates": [],
    "source_credentials": source,
}

output = Path(output_file)
output.parent.mkdir(parents=True, exist_ok=True)
# The file contains your personal login. Only you can read it.
with os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as file:
    json.dump(credentials, file, indent=2)
