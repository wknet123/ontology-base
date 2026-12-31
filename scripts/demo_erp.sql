CREATE TABLE customers (
  customer_id SERIAL PRIMARY KEY,
  name VARCHAR(200) NOT NULL,
  industry VARCHAR(100),
  region VARCHAR(100),
  created_at DATE
);
COMMENT ON TABLE customers IS '客户主数据';
COMMENT ON COLUMN customers.name IS '客户名称';
COMMENT ON COLUMN customers.industry IS '所属行业';
COMMENT ON COLUMN customers.region IS '所在区域';
CREATE TABLE products (
  product_id SERIAL PRIMARY KEY,
  sku VARCHAR(64) UNIQUE,
  name VARCHAR(200),
  category VARCHAR(100),
  unit_price NUMERIC(12,2)
);
COMMENT ON TABLE products IS '产品目录';
COMMENT ON COLUMN products.sku IS '产品编码';
COMMENT ON COLUMN products.unit_price IS '单价';
CREATE TABLE orders (
  order_id SERIAL PRIMARY KEY,
  customer_id INT REFERENCES customers(customer_id),
  order_date DATE,
  status VARCHAR(32),
  total_amount NUMERIC(14,2)
);
COMMENT ON TABLE orders IS '销售订单';
COMMENT ON COLUMN orders.customer_id IS '下单客户';
COMMENT ON COLUMN orders.total_amount IS '订单总额';
CREATE TABLE order_items (
  item_id SERIAL PRIMARY KEY,
  order_id INT REFERENCES orders(order_id),
  product_id INT REFERENCES products(product_id),
  quantity INT,
  unit_price NUMERIC(12,2),
  line_amount NUMERIC(14,2)
);
COMMENT ON TABLE order_items IS '订单明细（桥表）';
CREATE TABLE invoices (
  invoice_id SERIAL PRIMARY KEY,
  order_id INT REFERENCES orders(order_id),
  invoice_no VARCHAR(64),
  amount NUMERIC(14,2),
  issued_date DATE,
  status VARCHAR(32)
);
COMMENT ON TABLE invoices IS '发票';
COMMENT ON COLUMN invoices.invoice_no IS '发票号码';
INSERT INTO customers(name,industry,region,created_at) VALUES
 ('北京星辰科技有限公司','互联网','华北','2025-01-10'),
 ('上海云端数据服务有限公司','金融','华东','2025-03-22'),
 ('广州智造科技有限公司','制造','华南','2025-06-01');
INSERT INTO products(sku,name,category,unit_price) VALUES
 ('SKU-A100','云服务器 ECS','计算',1200.00),
 ('SKU-B200','对象存储 OSS','存储',300.00),
 ('SKU-C300','数据库 RDS','数据库',800.00);
INSERT INTO orders(customer_id,order_date,status,total_amount) VALUES
 (1,'2026-01-15','completed',3600.00),
 (2,'2026-02-20','completed',1100.00),
 (1,'2026-03-10','pending',800.00);
INSERT INTO order_items(order_id,product_id,quantity,unit_price,line_amount) VALUES
 (1,1,3,1200.00,3600.00),
 (2,2,1,300.00,300.00),
 (2,3,1,800.00,800.00),
 (3,3,1,800.00,800.00);
INSERT INTO invoices(order_id,invoice_no,amount,issued_date,status) VALUES
 (1,'INV-2026-001',3600.00,'2026-01-20','issued'),
 (2,'INV-2026-002',1100.00,'2026-02-25','issued');
