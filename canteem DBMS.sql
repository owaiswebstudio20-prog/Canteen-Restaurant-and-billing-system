--   Canteen / Restaurant Billing System

-- this script resets the database each time it runs
DROP DATABASE IF EXISTS canteen_db;
CREATE DATABASE canteen_db;
USE canteen_db;

-- MODULE 2: Menu Management

CREATE TABLE menu_items (
    item_id     INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    price       DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    category    VARCHAR(50)  NOT NULL,
    available   TINYINT      NOT NULL DEFAULT 1 CHECK (available IN (0,1)),
    created_at  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;


-- MODULE 1: Order & Billing Management

CREATE TABLE orders (
    order_id        INT AUTO_INCREMENT PRIMARY KEY,
    order_date      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    customer_name   VARCHAR(100) NOT NULL DEFAULT 'Walk-in',
	payment_method  ENUM('Cash') NOT NULL DEFAULT 'Cash',
    subtotal        DECIMAL(10,2) NOT NULL CHECK (subtotal >= 0),
    discount        DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (discount >= 0),
    total           DECIMAL(10,2) NOT NULL CHECK (total >= 0),
    CHECK (discount <= subtotal),                -- discount cannot exceed subtotal
    CHECK (total = subtotal - discount)          -- total = subtotal - discount
) ENGINE=InnoDB;

CREATE TABLE order_items (
    order_item_id   INT AUTO_INCREMENT PRIMARY KEY,
    order_id        INT NOT NULL,
    item_id         INT NOT NULL,
    quantity        INT NOT NULL CHECK (quantity > 0),
    unit_price      DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    line_total      DECIMAL(10,2) NOT NULL CHECK (line_total >= 0),
    CHECK (line_total = quantity * unit_price),  -- line_total = quantity x unit_price
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id)  REFERENCES menu_items(item_id) ON DELETE RESTRICT
) ENGINE=InnoDB;


-- MODULE 3: Sales & Reports

CREATE INDEX idx_orders_date ON orders(order_date);


-- SAMPLE DATA: Menu (item_id 1 to 18)

INSERT INTO menu_items (name, price, category) VALUES
('Zinger Burger',           550.00, 'Fast Food'),   -- id 1
('Chicken Roll',            350.00, 'Fast Food'),   -- id 2
('Club Sandwich',           600.00, 'Fast Food'),   -- id 3
('Crispy Chicken Burger',   450.00, 'Fast Food'),   -- id 4
('Spicy Crispy Burger',     500.00, 'Fast Food'),   -- id 5
('Grilled Chicken Burger',  350.00, 'Fast Food'),   -- id 6
('Spicy Zesty Wrap',        350.00, 'Fast Food'),   -- id 7
('Chicken Nuggets (6 pcs)', 450.00, 'Fast Food'),   -- id 8
('Cheese Fingers (5 pcs)',  420.00, 'Fast Food'),   -- id 9
('Chicken Tikka Roll',      350.00, 'Fast Food'),   -- id 10
('Hot Wings (6 pcs)',       350.00, 'Fast Food'),   -- id 11
('French Fries (Regular)',  150.00, 'Sides'),       -- id 12
('French Fries (Large)',    280.00, 'Sides'),       -- id 13
('Coleslaw',                130.00, 'Sides'),       -- id 14
('Pepsi',                   100.00, 'Drinks'),      -- id 15
('7 UP',                    100.00, 'Drinks'),      -- id 16
('Fanta',                   110.00, 'Drinks'),      -- id 17
('Mineral Water (1.5 L)',   110.00, 'Drinks');      -- id 18

-- SAMPLE DATA: Orders (today and previous days)
-- unit_price values match the menu prices above

-- Order 1: Osama (today, Cash)
-- 2 x Zinger Burger (550) + 1 x Pepsi (100)
-- Subtotal 1200, 10% discount 120, Total 1080
INSERT INTO orders (order_date, customer_name, payment_method, subtotal, discount, total)
VALUES (NOW(), 'Osama', 'Cash', 1200.00, 120.00, 1080.00);
SET @o1 = LAST_INSERT_ID();
INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES
(@o1, 1, 2, 550.00, 1100.00),
(@o1, 15, 1, 100.00, 100.00);

-- Order 2: Anum (yesterday, Cash)
-- 2 x Chicken Roll (350) + 2 x Fanta (110)
-- Subtotal 920, no discount, Total 920
INSERT INTO orders (order_date, customer_name, payment_method, subtotal, discount, total)
VALUES (NOW() - INTERVAL 1 DAY, 'Anum', 'Cash', 920.00, 0.00, 920.00);
SET @o2 = LAST_INSERT_ID();
INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES
(@o2, 2, 2, 350.00, 700.00),
(@o2, 17, 2, 110.00, 220.00);

-- Order 3: Walk-in (yesterday, Cash)
-- 1 x Club Sandwich (600) + 2 x French Fries Regular (150)
-- Subtotal 900, 10% discount 90, Total 810
INSERT INTO orders (order_date, customer_name, payment_method, subtotal, discount, total)
VALUES (NOW() - INTERVAL 1 DAY, 'Walk-in', 'Cash', 900.00, 90.00, 810.00);
SET @o3 = LAST_INSERT_ID();
INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES
(@o3, 3, 1, 600.00, 600.00),
(@o3, 12, 2, 150.00, 300.00);

-- Order 4: Abdur Raheem (2 days ago, Cash)
-- 1 x Crispy Chicken Burger (450) + 1 x Coleslaw (130)
-- Subtotal 580, no discount, Total 580
INSERT INTO orders (order_date, customer_name, payment_method, subtotal, discount, total)
VALUES (NOW() - INTERVAL 2 DAY, 'Abdur Raheem', 'Cash', 580.00, 0.00, 580.00);
SET @o4 = LAST_INSERT_ID();
INSERT INTO order_items (order_id, item_id, quantity, unit_price, line_total) VALUES
(@o4, 4, 1, 450.00, 450.00),
(@o4, 14, 1, 130.00, 130.00);


--   REPORTS (Module 3: Sales & Reports)

-- Report 1: Today's sales
SELECT COUNT(*) AS total_orders,
       IFNULL(SUM(total), 0) AS today_sales
FROM orders
WHERE order_date >= CURDATE()
  AND order_date <  CURDATE() + INTERVAL 1 DAY;

-- Report 2: Total revenue
SELECT IFNULL(SUM(total), 0) AS total_revenue
FROM orders;

-- Report 3: Daily sales (grouped by date)
SELECT DATE(order_date) AS sale_date,
       COUNT(*)         AS total_orders,
       SUM(total)       AS revenue
FROM orders
GROUP BY DATE(order_date)
ORDER BY sale_date;

-- Report 4: Order history
SELECT order_id, order_date, customer_name, payment_method, total
FROM orders
ORDER BY order_date DESC;

-- Report 5: Receipt (details of one order)
-- Change @receipt_id to view the receipt of any other order
SET @receipt_id = 1;
SELECT m.name,
       oi.quantity,
       oi.unit_price,
       oi.line_total
FROM order_items oi
JOIN menu_items m ON m.item_id = oi.item_id
WHERE oi.order_id = @receipt_id;

-- Report 6: Best-selling items
SELECT m.name,
       SUM(oi.quantity) AS total_sold
FROM order_items oi
JOIN menu_items m ON m.item_id = oi.item_id
GROUP BY m.item_id, m.name
ORDER BY total_sold DESC;

USE canteen_db;
-- 1 Menu_items
SELECT * FROM menu_items;

-- 2 Orders
SELECT * FROM orders;

-- 3 Orders_items
SELECT * FROM order_items;

-- 4 Order details with item names
SELECT o.order_id,
       o.customer_name,
       o.order_date,
       m.name AS item_name,
       oi.quantity,
       oi.unit_price,
       oi.line_total,
       o.subtotal,
       o.discount,
       o.total
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN menu_items m   ON m.item_id   = oi.item_id
ORDER BY o.order_id, oi.order_item_id;

-- 5 Total_revenue
SELECT IFNULL(SUM(total),0)AS total_revenue FROM orders;
