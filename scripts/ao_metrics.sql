SELECT t.name AS term, sa.name AS metric, s.sql_text
FROM sql_attribute sa
JOIN sql_attribute__sql sas ON sas.sql_attribute_id = sa.id
JOIN sql_attribute__term sat ON sat.sql_attribute_id = sa.id
JOIN term t ON t.id = sat.term_id
JOIN sql_attribute__sql ss ON ss.sql_attribute_id = sa.id
JOIN sql_query s ON s.id = ss.sql_query_id
LIMIT 10;
