SELECT table_schema, table_name FROM information_schema.tables
WHERE table_name ILIKE '%token%' OR table_name ILIKE '%user%' OR table_name ILIKE '%session%' OR table_name ILIKE '%account%'
ORDER BY 1, 2;
