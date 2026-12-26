# Set up Google Cloud

This guide is for a person who does not know Google Cloud. At the end, you have:

- a BigQuery dataset, `thelook_frozen`, with a copy of the TheLook tables
- two service accounts that can only read this dataset

A **service account** is an identity for a program. It does not have a password.

## 1. Create a project

1. Open <https://console.cloud.google.com/projectcreate>.
2. Give a name to the project and create it.
3. Copy the **project ID**. It can be different from the name.
4. Open <https://console.cloud.google.com/billing> and connect a billing account to the project.

Use a new project. You can then delete all the resources at the same time.

## 2. Control the cost

BigQuery gives 1 TiB of queries free each month. The TheLook tables are small.

Open <https://console.cloud.google.com/billing/budgets> and create a budget alert.
An alert sends an email. **It does not stop the cost.**

## 3. Sign in

Install the [gcloud CLI](https://cloud.google.com/sdk/docs/install). Then run:

```bash
gcloud auth login
gcloud auth application-default login
```

| Command | Who uses this login |
|---|---|
| `gcloud auth login` | You, when you type `gcloud` or `bq` commands |
| `gcloud auth application-default login` | The programs on your computer |

**Usual error:** `Reauthentication required`. Your login is too old. Run the two commands again.

## 4. Write the settings

```bash
cp .env.example .env
```

Set `GCP_PROJECT_ID` to your project ID. Set `CUBEJS_API_SECRET` to the result of `openssl rand -hex 32`.

## 5. Run the setup script

```bash
./infra/setup_gcp.sh
```

The script does these steps:

1. It enables the BigQuery API and the Service Account Credentials API.
2. It copies four tables into `thelook_frozen`.
3. It creates two service accounts, `cube-reader` and `sql-agent-reader`.
4. It writes one credentials file for each service account in `credentials/`.

**Expected result:** the last line is `Setup is complete.`

| Permission | Why it is necessary |
|---|---|
| BigQuery Job User | To run queries in the project |
| BigQuery Data Viewer, on `thelook_frozen` only | To read the tables |
| Service Account Token Creator, for you | To use the service accounts without a key |

**Usual error:** `Permission denied` immediately after the setup. Google Cloud can need some minutes to apply a permission. Wait, then try again.

**Keep `credentials/` private.** The files contain your personal login. Git ignores this folder.

## 6. Check the setup

```bash
bq query --project_id YOUR_PROJECT_ID --use_legacy_sql=false \
  'SELECT COUNT(*) AS order_items FROM thelook_frozen.order_items'
```

**Expected result:** one number. Your number can be different from the number in the article, because the public dataset can change.

## 7. Delete the resources

```bash
./infra/teardown_gcp.sh
```
