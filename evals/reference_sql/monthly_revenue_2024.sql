SELECT FORMAT_TIMESTAMP('%Y-%m', i.created_at) AS month, SUM(i.sale_price) AS revenue
FROM thelook_frozen.order_items AS i
WHERE i.status NOT IN ('Cancelled', 'Returned')
  AND EXTRACT(YEAR FROM i.created_at) = 2024
GROUP BY month
