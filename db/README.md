# Astro Platform — Database Migrations & Seeds

This directory contains PostgreSQL initialization scripts and local development seed data.

- `init/001_extensions.sql`: Enables `uuid-ossp`, `vector` (pgvector), and `pg_trgm`.
- `init/002_roles.sql`: Sets up development database roles and privileges.
- `seed/dev_user.sql`: Populates local development users and sample calculation settings.
