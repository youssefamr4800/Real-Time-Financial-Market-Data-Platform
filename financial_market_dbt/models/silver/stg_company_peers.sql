WITH source_data AS (

    SELECT
        payload.metadata.symbol::VARCHAR AS ticker,
        payload.metadata.batch_id::VARCHAR AS batch_id,
        payload.metadata.source::VARCHAR AS source,
        payload.metadata.endpoint::VARCHAR AS endpoint,
        payload.metadata.ingestion_timestamp::TIMESTAMPTZ AS ingestion_timestamp,
        payload.data AS peers,
        loaded_at

    FROM {{ source('finnhub', 'company_peers') }}

),

expanded_peers AS (

    SELECT
        s.ticker,
        s.batch_id,
        s.source,
        s.endpoint,
        s.ingestion_timestamp,
        s.loaded_at,

        peer::VARCHAR AS peer_ticker

    FROM source_data AS s,
         s.peers AS peer

),

ranked_peers AS (

    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY ticker, peer_ticker, batch_id
            ORDER BY ingestion_timestamp DESC, loaded_at DESC
        ) AS duplicate_rank,

        COUNT(*) OVER (
            PARTITION BY ticker, peer_ticker, batch_id
        ) AS relationship_occurrences

    FROM expanded_peers

)

SELECT
    ticker,
    peer_ticker,
    batch_id,
    source,
    endpoint,
    ingestion_timestamp,
    loaded_at

FROM ranked_peers
WHERE duplicate_rank = 1 AND ticker <> peer_ticker