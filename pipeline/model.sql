-- СЛОЙ B: модель DuckDB над Parquet-снапшотом. Боевую базу НЕ трогает.
-- Плейсхолдер {snap} подставляет build.py. Деньги считаем в DECIMAL, не float.

CREATE OR REPLACE TEMP VIEW v_orders AS
    SELECT order_id, store_id, CAST(order_ts AS DATE) AS order_date, status
    FROM read_parquet('{snap}/orders.parquet');

CREATE OR REPLACE TEMP VIEW v_items AS
    SELECT order_id, product_id, qty,
           CAST(price AS DECIMAL(18,2)) AS price          -- деньги в DECIMAL
    FROM read_parquet('{snap}/order_items.parquet');

CREATE OR REPLACE TEMP VIEW v_products AS
    SELECT product_id, name, category, CAST(cost AS DECIMAL(18,2)) AS cost
    FROM read_parquet('{snap}/products.parquet');

CREATE OR REPLACE TEMP VIEW v_stores AS
    SELECT store_id, store_name, region FROM read_parquet('{snap}/stores.parquet');

-- Витрина фактов: только завершённые заказы (грабли: отменённые завышают выручку).
CREATE OR REPLACE TABLE mart_sales AS
SELECT
    s.region,
    p.category,
    strftime(o.order_date, '%Y-%m')                    AS month,
    i.qty,
    i.price,
    i.qty * i.price                                    AS revenue,
    i.qty * (i.price - p.cost)                         AS margin,
    o.order_id
FROM v_items i
JOIN v_orders   o ON o.order_id   = i.order_id
JOIN v_products p ON p.product_id = i.product_id
JOIN v_stores   s ON s.store_id   = o.store_id
WHERE o.status = 'completed';
