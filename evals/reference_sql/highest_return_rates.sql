SELECT p.category, COUNTIF(i.status = 'Returned') / COUNT(*) AS return_rate
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.products AS p ON p.id = i.product_id
WHERE i.status IN ('Complete', 'Returned')
GROUP BY p.category
ORDER BY return_rate DESC
LIMIT 5
