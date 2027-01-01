SELECT table_name, column_name FROM information_schema.columns
WHERE table_name IN ('sql_attribute','sql_attribute__sql','sql_attribute__term','sql_query','term')
ORDER BY table_name, ordinal_position;
