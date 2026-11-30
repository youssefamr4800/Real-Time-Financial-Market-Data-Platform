WITH company_versions AS (

    SELECT
        ticker,
        company_name,
        country,
        currency,
        estimate_currency,
        exchange,
        ipo_date,
        industry,
        phone,
        website_url,
        logo_url,
        dbt_valid_from,
        dbt_valid_to

    FROM {{ ref('company_profiles_snapshot') }}

    WHERE NULLIF(TRIM(ticker), '') IS NOT NULL

),

final AS (

    SELECT
        MD5(
            COALESCE(ticker, '') || '|' ||
            COALESCE(
                TO_CHAR(dbt_valid_from, 'YYYY-MM-DD HH24:MI:SS.US'),
                ''
            )
        ) AS company_key,

        ticker,
        company_name,
        country,
        currency,
        estimate_currency,
        exchange,
        ipo_date,
        industry,
        phone,
        website_url,
        logo_url,

        dbt_valid_from,
        dbt_valid_to,

        CASE
            WHEN dbt_valid_to IS NULL THEN TRUE
            ELSE FALSE
        END AS is_current

    FROM company_versions

)

SELECT * FROM final