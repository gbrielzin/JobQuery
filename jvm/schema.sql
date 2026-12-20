-- Camada bronze: a vaga crua, exatamente como a Gupy entrega (jsonb).
CREATE TABLE IF NOT EXISTS bronze_vagas (
    id              BIGINT PRIMARY KEY,
    payload         JSONB NOT NULL,
    hash_descricao  TEXT NOT NULL,
    primeira_vez    TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultima_vez      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Camada prata: a vaga limpa, uma linha por vaga, pronta para análise.
CREATE TABLE IF NOT EXISTS prata_vagas (
    id               BIGINT PRIMARY KEY,
    hash_descricao   TEXT NOT NULL,
    titulo           TEXT,
    empresa          TEXT,
    cidade           TEXT,
    estado           TEXT,
    modelo_trabalho  TEXT,
    tipo             TEXT,
    publicada_em     TIMESTAMPTZ,
    sintetica        BOOLEAN NOT NULL DEFAULT false, -- true = gerada pelo teste de carga
    atualizado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_prata_cidade ON prata_vagas (cidade);
CREATE INDEX IF NOT EXISTS idx_prata_modelo ON prata_vagas (modelo_trabalho);
