SELECT COUNT(DISTINCT i.order_id) AS order_count
FROM thelook_frozen.order_items AS i
JOIN thelook_frozen.users AS u ON u.id = i.user_id
WHERE i.status NOT IN ('Cancelled', 'Returned')
  AND u.country IN ('Spain', 'España')
