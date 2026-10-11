-- Seed dev user
-- Password is 'password123' hashed with BCrypt
INSERT INTO users (id, email, password_hash, language, plan, created_at, updated_at)
VALUES (
    'a0000000-0000-0000-0000-000000000001',
    'dev@astroplatform.com',
    '$2a$10$7EqJtq98hPqEX7fNZaFWoOhi5b7oQ7eWv4p0K4hW1tB5s3m/c9o8G',
    'en',
    'pro',
    NOW(),
    NOW()
) ON CONFLICT (email) DO NOTHING;
