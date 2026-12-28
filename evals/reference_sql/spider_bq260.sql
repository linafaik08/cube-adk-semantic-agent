-- Adapted from Spider 2.0-Lite, question sf_bq260 (MIT License).
WITH new_users AS (
  SELECT
    gender,
    age,
    MIN(age) OVER (PARTITION BY gender) AS youngest,
    MAX(age) OVER (PARTITION BY gender) AS oldest
  FROM thelook_frozen.users
  WHERE DATE(created_at) BETWEEN '2019-01-01' AND '2022-04-30'
)
SELECT gender, COUNTIF(age = youngest) AS youngest_users, COUNTIF(age = oldest) AS oldest_users
FROM new_users
GROUP BY gender
