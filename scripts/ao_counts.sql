SELECT (SELECT count(*) FROM term) AS terms, (SELECT count(*) FROM sql_attribute) AS sql_attrs, (SELECT count(*) FROM column_attribute) AS col_attrs, (SELECT count(*) FROM catalog_table) AS tables;
