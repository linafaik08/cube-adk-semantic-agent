SELECT SUM(i.sale_price - p.cost) AS profit
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.products AS p ON p.id = i.product_id
JOIN thelook_frozen.users AS u ON u.id = i.user_id
WHERE i.status NOT IN ('Cancelled', 'Returned')
  AND EXTRACT(YEAR FROM i.created_at) = 2024
  AND p.category = 'Jeans'
  AND u.country = 'Japan'
