# Database Schema Specification

All migrations are managed using **Alembic** (`backend/alembic/versions/`).

## Migrations Overview
- `0001_users_and_auth.py`: `users`, `refresh_tokens`.
- `0002_birth_profiles_and_charts.py`: `birth_profiles`, `calc_settings`, `engine_versions`, `chart_snapshots`.
- `0003_timeline.py`: `dasha_periods`, `timeline_entries`.
- `0004_rules_and_knowledge.py`: Enables `vector` and `pg_trgm`; creates `astro_rules`, `rule_versions`, `knowledge_documents`, `knowledge_chunks`.
- `0005_predictions_chat_feedback.py`: `predictions`, `prediction_evidence`, `chat_sessions`, `chat_messages`, `feedback`, `outcome_reports`.
- `0006_subscriptions.py`: `subscriptions`, `entitlements`, `payment_refs`.
- `0007_audit_logs.py`: `audit_logs`.

## Extensions
- `pgcrypto` for UUID v4 generation (`gen_random_uuid()`).
- `vector` (pgvector) for embedding similarity search (`Vector(1536)`).
- `pg_trgm` for trigram matching and fuzzy text search.

## Core Relational Tables

### 1. `users`
- `id` UUID PRIMARY KEY
- `email` VARCHAR(255) UNIQUE NOT NULL
- `password_hash` VARCHAR(255) NOT NULL
- `language` VARCHAR(10) DEFAULT 'en'
- `plan` VARCHAR(50) DEFAULT 'free'
- `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()
- `updated_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 2. `refresh_tokens`
- `id` UUID PRIMARY KEY
- `user_id` UUID REFERENCES users(id) ON DELETE CASCADE
- `token_hash` VARCHAR(255) NOT NULL
- `expires_at` TIMESTAMPTZ NOT NULL
- `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 3. `birth_profiles`
- `id` UUID PRIMARY KEY
- `user_id` UUID REFERENCES users(id) ON DELETE CASCADE
- `name` VARCHAR(255) NOT NULL
- `birth_date` DATE NOT NULL
- `birth_time` TIME NOT NULL
- `place` VARCHAR(255) NOT NULL
- `latitude` NUMERIC(9,6) NOT NULL
- `longitude` NUMERIC(9,6) NOT NULL
- `timezone` VARCHAR(100) NOT NULL
- `birth_time_accuracy` VARCHAR(50) DEFAULT 'exact'
- `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()
- `updated_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 4. `calc_settings`
- `id` UUID PRIMARY KEY
- `name` VARCHAR(100) UNIQUE NOT NULL
- `ayanamsa` VARCHAR(50) NOT NULL
- `house_system` VARCHAR(50) NOT NULL
- `dasha_system` VARCHAR(50) NOT NULL
- `version` VARCHAR(50) NOT NULL

### 5. `engine_versions`
- `id` UUID PRIMARY KEY
- `version_tag` VARCHAR(50) UNIQUE NOT NULL
- `git_commit` VARCHAR(100)
- `deployed_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 6. `chart_snapshots`
- `id` UUID PRIMARY KEY
- `profile_id` UUID REFERENCES birth_profiles(id) ON DELETE CASCADE
- `settings_id` UUID REFERENCES calc_settings(id)
- `engine_version` VARCHAR(50) NOT NULL
- `chart_data` JSONB NOT NULL
- `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 7. `dasha_periods`
- `id` UUID PRIMARY KEY
- `chart_snapshot_id` UUID REFERENCES chart_snapshots(id) ON DELETE CASCADE
- `level` INT NOT NULL -- 1=Mahadasha, 2=Antardasha, 3=Pratyantardasha
- `planet` VARCHAR(50) NOT NULL
- `start_date` DATE NOT NULL
- `end_date` DATE NOT NULL

### 8. `timeline_entries`
- `id` UUID PRIMARY KEY
- `profile_id` UUID REFERENCES birth_profiles(id) ON DELETE CASCADE
- `entry_date` DATE NOT NULL
- `event_type` VARCHAR(100) NOT NULL
- `interpretation` TEXT NOT NULL
- `rule_ids` TEXT[] NOT NULL
- `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()

### 9. `astro_rules` & `rule_versions`
- `astro_rules`: `id` VARCHAR(100) PRIMARY KEY, `tradition` VARCHAR(50), `topic` VARCHAR(50)
- `rule_versions`: `id` UUID PRIMARY KEY, `rule_id` VARCHAR(100) REFERENCES astro_rules(id), `version` INT NOT NULL, `rule_body` JSONB NOT NULL, `review_status` VARCHAR(50)

### 10. `knowledge_documents` & `knowledge_chunks`
- `knowledge_documents`: `id` UUID PRIMARY KEY, `source` VARCHAR(255), `author` VARCHAR(255), `edition` VARCHAR(100), `tradition` VARCHAR(50), `language` VARCHAR(10), `licence` VARCHAR(100), `review_status` VARCHAR(50)
- `knowledge_chunks`: `id` UUID PRIMARY KEY, `document_id` UUID REFERENCES knowledge_documents(id) ON DELETE CASCADE, `chunk_text` TEXT NOT NULL, `metadata` JSONB, `embedding` vector(1536), `tsv` tsvector

### 11. `predictions` & `prediction_evidence`
- `predictions`: `id` UUID PRIMARY KEY, `user_id` UUID REFERENCES users(id), `chart_snapshot_id` UUID REFERENCES chart_snapshots(id), `question` TEXT NOT NULL, `answer_json` JSONB NOT NULL, `created_at` TIMESTAMPTZ NOT NULL DEFAULT NOW()
- `prediction_evidence`: `id` UUID PRIMARY KEY, `prediction_id` UUID REFERENCES predictions(id) ON DELETE CASCADE, `rule_ids` TEXT[], `chunk_ids` UUID[]

### 12. Chat, Feedback & Billing
- `chat_sessions`, `chat_messages`
- `feedback`, `outcome_reports`
- `subscriptions`, `entitlements`, `payment_refs`
- `audit_logs`
