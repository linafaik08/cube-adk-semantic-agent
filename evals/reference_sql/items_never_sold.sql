SELECT COUNT(*) AS products
FROM thelook_frozen.products AS p
LEFT JOIN thelook_frozen.order_items AS i ON i.product_id = p.id
WHERE i.id IS NULL
