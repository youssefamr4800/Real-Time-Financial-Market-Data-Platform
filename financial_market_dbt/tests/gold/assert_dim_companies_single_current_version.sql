SELECT ticker
FROM {{ ref('dim_companies') }}
GROUP BY ticker
HAVING SUM(
    CASE WHEN is_current THEN 1 ELSE 0 END
) <> 1