WITH peer_relationships AS (
    SELECT
        ticker,
        peer_ticker,
        batch_id,
        source,
        endpoint,
        ingestion_timestamp,
        loaded_at
    FROM {{ ref('stg_company_peers') }}
),

enriched_relationships AS (
    SELECT
        source_company.company_key,
        peer_company.company_key AS peer_company_key,

        relationships.ticker,
        relationships.peer_ticker,
        relationships.batch_id,
        relationships.source,
        relationships.endpoint,
        relationships.ingestion_timestamp,
        relationships.loaded_at,
        
        CASE
            WHEN peer_company.company_key IS NOT NULL THEN TRUE
            ELSE FALSE
        END AS is_peer_company_in_dim

    FROM peer_relationships AS relationships

    INNER JOIN {{ ref('dim_companies') }} AS source_company
        ON relationships.ticker = source_company.ticker
        AND source_company.is_current = TRUE

    LEFT JOIN {{ ref('dim_companies') }} AS peer_company
        ON relationships.peer_ticker = peer_company.ticker
        AND peer_company.is_current = TRUE
)

SELECT
    MD5(
        ticker || '|' ||
        peer_ticker || '|' ||
        batch_id
    ) AS company_peer_key,

    company_key,
    peer_company_key,
    ticker,
    peer_ticker,
    batch_id,
    source,
    endpoint,
    ingestion_timestamp,
    loaded_at,
    is_peer_company_in_dim

FROM enriched_relationships