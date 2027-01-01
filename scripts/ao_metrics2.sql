SELECT t.name AS term, sa.name AS metric, sa.certified, sq.sql_full_query
FROM sql_attribute sa
JOIN sql_attribute__term sat ON sat.attribute_id = sa.id
JOIN term t ON t.id = sat.term_id
JOIN sql_attribute__sql sas ON sas.attribute_id = sa.id
JOIN sql_query sq ON sq.id = sas.sql_query_id
WHERE sa.certified = true
LIMIT 8;
