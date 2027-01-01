DELETE FROM catalog_column WHERE table_id IN (SELECT id FROM catalog_table WHERE source_id = (SELECT id FROM source WHERE name='wwi-sales') AND schema='public');
DELETE FROM catalog_table WHERE source_id = (SELECT id FROM source WHERE name='wwi-sales') AND schema='public';
SELECT schema, count(*) FROM catalog_table WHERE source_id = (SELECT id FROM source WHERE name='wwi-sales') GROUP BY schema;
