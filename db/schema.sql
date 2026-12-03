CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE contracts (
    id                BIGSERIAL PRIMARY KEY,
    contract_number   TEXT NOT NULL UNIQUE,
    inn               TEXT NOT NULL,
    counterparty_name TEXT NOT NULL,
    description       TEXT NOT NULL,
    source_path       TEXT NOT NULL,
    created_at        TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_contracts_inn          ON contracts (inn);
CREATE INDEX idx_contracts_number       ON contracts (contract_number);
CREATE INDEX idx_contracts_description  ON contracts USING gin (to_tsvector('russian', description));

CREATE TABLE chunks (
    chunk_id        TEXT PRIMARY KEY,
    contract_id     BIGINT REFERENCES contracts(id) ON DELETE CASCADE,
    text            TEXT NOT NULL,
    page            INT NOT NULL,
    embedding       vector(1024)
);

CREATE INDEX idx_chunks_embedding ON chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 128);

CREATE INDEX idx_chunks_fts ON chunks USING gin (to_tsvector('russian', text));