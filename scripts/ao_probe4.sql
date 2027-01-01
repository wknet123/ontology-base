SELECT table_schema, table_name FROM information_schema.tables WHERE table_name ILIKE '%api%' OR table_name ILIKE '%key%' OR table_name ILIKE '%token%';
