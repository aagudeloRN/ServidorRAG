-- Table for entity visibility curation
-- Allows curators to hide noisy entities without modifying LightRAG data

CREATE TABLE IF NOT EXISTS entity_visibility (
    id SERIAL PRIMARY KEY,
    entity_name VARCHAR(500) NOT NULL UNIQUE,
    is_hidden BOOLEAN DEFAULT TRUE,
    hidden_reason VARCHAR(50),  -- 'auto_filter', 'manual', etc.
    curator_username VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_entity_visibility_entity ON entity_visibility(entity_name);
CREATE INDEX IF NOT EXISTS idx_entity_visibility_hidden ON entity_visibility(is_hidden);

-- Function to check if entity should be auto-filtered
CREATE OR REPLACE FUNCTION should_auto_filter_entity(entity_name TEXT) RETURNS BOOLEAN AS $$
BEGIN
    -- Filter phone numbers (7-15 digits, optionally with spaces/dashes)
    IF entity_name ~ '^\(?[0-9]{3}\)?[-.\s]?[0-9]{3,4}[-.\s]?[0-9]{3,4}$' THEN
        RETURN TRUE;
    END IF;
    
    -- Filter pure numbers
    IF entity_name ~ '^[0-9]+$' THEN
        RETURN TRUE;
    END IF;
    
    -- Filter single or double characters
    IF LENGTH(TRIM(entity_name)) <= 2 THEN
        RETURN TRUE;
    END IF;
    
    -- Filter common address patterns (Calle/Carrera + number)
    IF entity_name ~* '^(calle|carrera|avenida|av\.?|kr\.?|cl\.?)\s*\d+' THEN
        RETURN TRUE;
    END IF;
    
    -- Filter URLs
    IF entity_name ~* '^(https?://|www\.)' THEN
        RETURN TRUE;
    END IF;
    
    -- Filter emails
    IF entity_name ~* '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$' THEN
        RETURN TRUE;
    END IF;
    
    RETURN FALSE;
END;
$$ LANGUAGE plpgsql IMMUTABLE;
