-- Copy the public tables. The copy does not change when Google updates the source.
CREATE SCHEMA IF NOT EXISTS thelook_frozen OPTIONS (location = 'US');

CREATE TABLE IF NOT EXISTS thelook_frozen.users AS
SELECT * FROM `bigquery-public-data.thelook_ecommerce.users`;

CREATE TABLE IF NOT EXISTS thelook_frozen.orders AS
SELECT * FROM `bigquery-public-data.thelook_ecommerce.orders`;

CREATE TABLE IF NOT EXISTS thelook_frozen.order_items AS
SELECT * FROM `bigquery-public-data.thelook_ecommerce.order_items`;

CREATE TABLE IF NOT EXISTS thelook_frozen.products AS
SELECT * FROM `bigquery-public-data.thelook_ecommerce.products`;
