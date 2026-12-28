SELECT p.brand, SUM(i.sale_price - p.cost) AS profit
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.products AS p ON p.id = i.product_id
WHERE i.status NOT IN ('Cancelled', 'Returned')
  AND EXTRACT(YEAR FROM i.created_at) = 2023
GROUP BY p.brand
ORDER BY profit DESC
LIMIT 5
