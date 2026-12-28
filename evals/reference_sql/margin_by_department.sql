SELECT
  p.department,
  SUM(i.sale_price - p.cost) / SUM(i.sale_price) AS profit_margin
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.products AS p ON p.id = i.product_id
WHERE i.status NOT IN ('Cancelled', 'Returned')
GROUP BY p.department
