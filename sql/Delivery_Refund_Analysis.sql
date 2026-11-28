-- Quick-Commerce Delivery & Refund Analysis
-- Table: orders (one row per order). Standard SQL; minor syntax changes may be needed per DBMS.
-- NOTE: written to match the CSV columns; not executed against a database in this session.

CREATE TABLE orders (
    order_id          VARCHAR(12) PRIMARY KEY,
    customer_id       VARCHAR(12),
    platform          VARCHAR(30),
    order_time_raw    VARCHAR(20),   -- corrupted in source (mm:ss.f); not usable as a datetime
    delivery_minutes  INT,
    product_category  VARCHAR(30),
    order_value_inr   INT,
    customer_feedback VARCHAR(60),
    service_rating    INT,
    delivery_delay    VARCHAR(3),    -- 'Yes' when delivery_minutes > 40 in this data
    refund_requested  VARCHAR(3)     -- 'Yes' when service_rating <= 2 in this data
);

-- 1. Headline KPIs
SELECT COUNT(*)                                                        AS total_orders,
       SUM(order_value_inr)                                            AS total_value_inr,
       AVG(CASE WHEN delivery_delay='Yes' THEN 1.0 ELSE 0 END)         AS late_rate,
       AVG(service_rating * 1.0)                                       AS avg_rating,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END)       AS refund_rate,
       SUM(CASE WHEN refund_requested='Yes' THEN order_value_inr END)  AS refunded_value_inr
FROM orders;

-- 2. Hypothesis test: does delay affect refunds and ratings?
SELECT delivery_delay,
       COUNT(*)                                                    AS orders,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END)   AS refund_rate,
       AVG(service_rating * 1.0)                                   AS avg_rating
FROM orders GROUP BY delivery_delay;

-- 3. Platform performance
SELECT platform, COUNT(*) AS orders,
       AVG(CASE WHEN delivery_delay='Yes' THEN 1.0 ELSE 0 END)   AS late_rate,
       AVG(service_rating * 1.0)                                 AS avg_rating,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END) AS refund_rate,
       AVG(delivery_minutes * 1.0)                               AS avg_minutes
FROM orders GROUP BY platform ORDER BY refund_rate DESC;

-- 4. Category performance
SELECT product_category, COUNT(*) AS orders,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END) AS refund_rate,
       AVG(order_value_inr * 1.0)                                AS avg_order_value
FROM orders GROUP BY product_category ORDER BY refund_rate DESC;

-- 5. Refund drivers by complaint type (refund-requested orders only)
SELECT customer_feedback, COUNT(*) AS refund_orders, SUM(order_value_inr) AS refunded_value_inr,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)       AS pct_of_refunds
FROM orders WHERE refund_requested='Yes'
GROUP BY customer_feedback ORDER BY refund_orders DESC;

-- 6. Refund rate by delivery-time band
SELECT CASE WHEN delivery_minutes <= 20 THEN '1: <=20'
            WHEN delivery_minutes <= 30 THEN '2: 21-30'
            WHEN delivery_minutes <= 40 THEN '3: 31-40'
            WHEN delivery_minutes <= 50 THEN '4: 41-50'
            ELSE '5: 51+' END AS band,
       COUNT(*) AS orders,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END) AS refund_rate,
       AVG(service_rating * 1.0)                                 AS avg_rating
FROM orders GROUP BY 1 ORDER BY 1;

-- 7. Data-quality check: 'late' complaints on orders flagged on-time
SELECT COUNT(*) AS late_complaints,
       SUM(CASE WHEN delivery_delay='No' THEN 1 ELSE 0 END) AS on_time_flagged
FROM orders WHERE customer_feedback = 'Very late delivery, not happy.';

-- 8. Repeat-refund customers
SELECT customer_id, COUNT(*) AS orders,
       SUM(CASE WHEN refund_requested='Yes' THEN 1 ELSE 0 END) AS refunds,
       AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END) AS refund_rate
FROM orders GROUP BY customer_id
HAVING AVG(CASE WHEN refund_requested='Yes' THEN 1.0 ELSE 0 END) >= 0.6
ORDER BY refund_rate DESC, refunds DESC;
