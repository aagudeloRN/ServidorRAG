-- Crear tabla de usuarios si no existe
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    role VARCHAR(20) DEFAULT 'user', -- 'admin', 'curator', 'user'
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Crear tabla de tokens revocados (para logout)
CREATE TABLE IF NOT EXISTS revoked_tokens (
    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    token VARCHAR(500) UNIQUE NOT NULL,
    revoked_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insertar usuario admin inicial
INSERT INTO users (username, email, password_hash, full_name, role, is_active)
VALUES (
    'admin@test.com', 
    'admin@test.com', 
    '$2b$12$khiYz5ATyEpQMqRySRKA4u8BWcmriFouthpV5jvaBu7tTAmWKvLCe', -- admin123
    'System Administrator', 
    'admin', 
    TRUE
) ON CONFLICT (username) DO NOTHING;
