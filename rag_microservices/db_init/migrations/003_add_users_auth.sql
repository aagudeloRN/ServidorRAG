-- Migración 003: Sistema de Autenticación
-- Fecha: 2025-11-28
-- Descripción: Agrega tabla de usuarios con autenticación JWT y sistema de roles

-- Tabla de usuarios
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(20) NOT NULL DEFAULT 'invitado',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP,
    CONSTRAINT valid_role CHECK (role IN ('admin', 'invitado'))
);

-- Índices para optimizar búsquedas
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

-- Trigger para actualizar updated_at
CREATE TRIGGER update_users_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

-- Usuario admin por defecto
-- Password: admin123 (hash bcrypt)
INSERT INTO users (username, email, password_hash, full_name, role)
VALUES (
    'admin',
    'admin@localhost',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS.sC.FUO',
    'Administrador',
    'admin'
) ON CONFLICT (username) DO NOTHING;

-- Tabla de tokens revocados (para logout)
CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti VARCHAR(255) PRIMARY KEY,
    revoked_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP NOT NULL
);

-- Índice para limpieza automática de tokens expirados
CREATE INDEX idx_revoked_tokens_expires ON revoked_tokens(expires_at);

-- Comentarios
COMMENT ON TABLE users IS 'Usuarios del sistema con autenticación JWT';
COMMENT ON TABLE revoked_tokens IS 'Tokens JWT revocados (logout)';
COMMENT ON COLUMN users.role IS 'Rol del usuario: admin (acceso total) o invitado (solo lectura)';
