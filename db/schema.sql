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