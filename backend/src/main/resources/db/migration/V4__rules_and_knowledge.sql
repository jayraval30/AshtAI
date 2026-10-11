-- V4: Astrological Rules and Classical Knowledge Base
CREATE TABLE IF NOT EXISTS astro_rules (
    id VARCHAR(100) PRIMARY KEY,
    tradition VARCHAR(50) NOT NULL,
    topic VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS rule_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id VARCHAR(100) NOT NULL REFERENCES astro_rules(id) ON DELETE CASCADE,
    version INT NOT NULL,
    rule_body JSONB NOT NULL,
    review_status VARCHAR(50) NOT NULL DEFAULT 'draft',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS knowledge_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source VARCHAR(255) NOT NULL,
    author VARCHAR(255) NOT NULL,
    edition VARCHAR(100),
    tradition VARCHAR(50) NOT NULL,
    language VARCHAR(10) NOT NULL DEFAULT 'en',
    licence VARCHAR(100) NOT NULL,
    review_status VARCHAR(50) NOT NULL DEFAULT 'verified',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    chunk_text TEXT NOT NULL,
    metadata JSONB,
    embedding vector(1536),
    tsv tsvector
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_doc ON knowledge_chunks(document_id);
