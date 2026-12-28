SELECT traffic_source, COUNT(*) AS customers
FROM thelook_frozen.users
GROUP BY traffic_source
