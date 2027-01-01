SELECT table_name FROM information_schema.tables WHERE table_schema='application';
SELECT column_name FROM information_schema.columns WHERE table_schema='application' AND table_name='stateprovinces' AND (column_name ILIKE '%name%' OR column_name ILIKE '%stateprovinceid%');
SELECT SUM(ol.quantity*ol.unitprice) AS revenue
FROM sales.orderlines ol
JOIN sales.orders o ON ol.orderid=o.orderid
JOIN sales.customers c ON o.customerid=c.customerid
JOIN application.cities ci ON c.deliverycityid=ci.cityid
JOIN application.stateprovinces st ON ci.stateprovinceid=st.stateprovinceid
JOIN warehouse.stockitems si ON ol.stockitemid=si.stockitemid
WHERE si.stockitemname='USB food flash drive - sushi roll'
AND st.stateprovincename='Pennsylvania'
AND o.orderdate >= '2015-06-01' AND o.orderdate < '2015-07-01';
