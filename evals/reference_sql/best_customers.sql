SELECT i.user_id AS customer_id, SUM(i.sale_price) AS revenue
FROM thelook_frozen.order_items AS i
WHERE i.status NOT IN ('Cancelled', 'Returned')
GROUP BY customer_id
ORDER BY revenue DESC
LIMIT 5
