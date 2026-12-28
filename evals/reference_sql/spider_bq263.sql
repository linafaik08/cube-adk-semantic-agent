-- Adapted from Spider 2.0-Lite, question sf_bq263 (MIT License).
SELECT
  FORMAT_TIMESTAMP('%Y-%m', o.created_at) AS month,
  SUM(i.sale_price) AS sales,
  SUM(p.cost) AS cost,
  COUNT(DISTINCT o.order_id) AS orders
FROM thelook_frozen.orders AS o
JOIN thelook_frozen.order_items AS i ON i.order_id = o.order_id
JOIN thelook_frozen.products AS p ON p.id = i.product_id
WHERE o.status = 'Complete'
  AND p.category = 'Sleep & Lounge'
  AND EXTRACT(YEAR FROM o.created_at) = 2023
GROUP BY month
