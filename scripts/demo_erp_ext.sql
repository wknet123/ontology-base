CREATE TABLE payments (
  payment_id SERIAL PRIMARY KEY,
  order_ref INT,
  pay_method VARCHAR(32),
  amount NUMERIC(14,2),
  paid_at DATE
);
COMMENT ON TABLE payments IS '支付记录';
COMMENT ON COLUMN payments.order_ref IS '关联订单（未声明外键）';
INSERT INTO payments(order_ref,pay_method,amount,paid_at) VALUES
 (1,'企业支付',3600.00,'2026-01-16'),
 (2,'企业支付',1100.00,'2026-02-21'),
 (3,'企业支付',800.00,'2026-03-11');
CREATE TABLE orders_archive (
  order_id SERIAL PRIMARY KEY,
  customer_id INT,
  order_date DATE,
  status VARCHAR(32),
  total_amount NUMERIC(14,2)
);
COMMENT ON TABLE orders_archive IS '历史订单归档（与 orders 同构）';
INSERT INTO orders_archive(customer_id,order_date,status,total_amount) VALUES
 (3,'2025-12-01','completed',500.00);
