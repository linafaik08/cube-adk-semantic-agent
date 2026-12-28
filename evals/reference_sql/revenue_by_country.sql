SELECT IF(u.country = 'España', 'Spain', u.country) AS country, SUM(i.sale_price) AS revenue
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.users AS u ON u.id = i.user_id
WHERE i.status NOT IN ('Cancelled', 'Returned')
GROUP BY country
