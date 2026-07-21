

SET NAMES utf8mb4;
SET time_zone = '+00:00';
SET FOREIGN_KEY_CHECKS = 0;

USE ecommerce;

CREATE TABLE categories (
    category_id   INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    parent_id     INT UNSIGNED NULL,
    slug          VARCHAR(80)  NOT NULL,
    name          VARCHAR(120) NOT NULL,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_categories_slug (slug),
    KEY idx_categories_parent (parent_id),
    CONSTRAINT fk_categories_parent
        FOREIGN KEY (parent_id) REFERENCES categories (category_id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Product taxonomy.';

CREATE TABLE customers (
    customer_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_uuid    CHAR(36)     NOT NULL,
    email            VARCHAR(255) NOT NULL,
    phone            VARCHAR(32)  NOT NULL,
    first_name       VARCHAR(80)  NOT NULL,
    last_name        VARCHAR(80)  NOT NULL,
    birth_date       DATE         NULL,
    signup_ip        VARBINARY(16) NULL COMMENT 'PII: IPv4/IPv6 at registration',
    marketing_opt_in TINYINT(1)   NOT NULL DEFAULT 0,
    created_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_customers_uuid (customer_uuid),
    UNIQUE KEY uq_customers_email (email),
    KEY idx_customers_phone (phone)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='Shopper accounts; email/phone/birth_date are sensitive.';

CREATE TABLE addresses (
    address_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id   INT UNSIGNED NOT NULL,
    label         VARCHAR(40)  NOT NULL DEFAULT 'home',
    line1         VARCHAR(200) NOT NULL,
    line2         VARCHAR(200) NULL,
    city          VARCHAR(80)  NOT NULL,
    postal_code   VARCHAR(20)  NOT NULL,
    country_code  CHAR(2)      NOT NULL DEFAULT 'TR',
    phone         VARCHAR(32)  NULL COMMENT 'PII: delivery contact phone',
    is_default    TINYINT(1)   NOT NULL DEFAULT 0,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_addresses_customer (customer_id),
    CONSTRAINT fk_addresses_customer
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE products (
    product_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    category_id   INT UNSIGNED NOT NULL,
    sku           VARCHAR(40)  NOT NULL,
    name          VARCHAR(200) NOT NULL,
    description   TEXT         NULL,
    unit_price    DECIMAL(12, 2) NOT NULL,
    stock_qty     INT UNSIGNED NOT NULL DEFAULT 0,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_products_sku (sku),
    KEY idx_products_category (category_id),
    KEY idx_products_active (is_active),
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories (category_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE orders (
    order_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id    INT UNSIGNED NOT NULL,
    order_number   VARCHAR(24)  NOT NULL,
    status         ENUM('pending', 'paid', 'shipped', 'delivered', 'cancelled', 'refunded') NOT NULL DEFAULT 'pending',
    currency_code  CHAR(3)      NOT NULL DEFAULT 'TRY',
    subtotal       DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    shipping_fee   DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    tax_amount     DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    total_amount   DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    placed_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    client_ip      VARBINARY(16) NULL COMMENT 'PII: checkout client IP',
    UNIQUE KEY uq_orders_number (order_number),
    KEY idx_orders_customer (customer_id),
    KEY idx_orders_status_placed (status, placed_at),
    CONSTRAINT fk_orders_customer
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE order_items (
    order_item_id  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id       INT UNSIGNED NOT NULL,
    product_id     INT UNSIGNED NOT NULL,
    quantity       INT UNSIGNED NOT NULL DEFAULT 1,
    unit_price     DECIMAL(12, 2) NOT NULL,
    line_total     DECIMAL(12, 2) NOT NULL,
    KEY idx_order_items_order (order_id),
    KEY idx_order_items_product (product_id),
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id) REFERENCES products (product_id)
        ON DELETE RESTRICT,
    CONSTRAINT chk_order_items_qty CHECK (quantity > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE payments (
    payment_id       INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id         INT UNSIGNED NOT NULL,
    payment_method   ENUM('card', 'bank_transfer', 'wallet') NOT NULL,
    status           ENUM('authorized', 'captured', 'failed', 'refunded') NOT NULL DEFAULT 'authorized',
    amount           DECIMAL(12, 2) NOT NULL,
    card_last4       CHAR(4)      NULL COMMENT 'PCI-related: last four digits only',
    cardholder_name  VARCHAR(120) NULL,
    iban             VARCHAR(34)  NULL COMMENT 'PII/financial: bank transfer IBAN',
    processor_ref    VARCHAR(64)  NULL,
    paid_at          DATETIME     NULL,
    KEY idx_payments_order (order_id),
    KEY idx_payments_status (status),
    CONSTRAINT fk_payments_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE shipments (
    shipment_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id        INT UNSIGNED NOT NULL,
    address_id      INT UNSIGNED NOT NULL,
    carrier_code    VARCHAR(20)  NOT NULL,
    tracking_number VARCHAR(64)  NOT NULL,
    status          ENUM('label_created', 'in_transit', 'out_for_delivery', 'delivered', 'returned') NOT NULL DEFAULT 'label_created',
    shipped_at      DATETIME     NULL,
    delivered_at    DATETIME     NULL,
    UNIQUE KEY uq_shipments_tracking (tracking_number),
    KEY idx_shipments_order (order_id),
    CONSTRAINT fk_shipments_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_shipments_address
        FOREIGN KEY (address_id) REFERENCES addresses (address_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE OR REPLACE VIEW v_order_summary AS
SELECT
    o.order_id,
    o.order_number,
    o.status AS order_status,
    c.customer_id,
    c.email,
    c.phone,
    o.total_amount,
    o.placed_at,
    COUNT(oi.order_item_id) AS line_count,
    COALESCE(SUM(p.amount), 0) AS captured_payments
FROM orders o
INNER JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN order_items oi ON oi.order_id = o.order_id
LEFT JOIN payments p ON p.order_id = o.order_id AND p.status = 'captured'
GROUP BY o.order_id, o.order_number, o.status, c.customer_id, c.email, c.phone, o.total_amount, o.placed_at;

INSERT INTO categories (category_id, parent_id, slug, name) VALUES
(1, NULL, 'electronics', 'Electronics'),
(2, NULL, 'home', 'Home & Living'),
(3, NULL, 'fashion', 'Fashion'),
(4, 1, 'audio', 'Audio'),
(5, 1, 'computing', 'Computing'),
(6, 2, 'kitchen', 'Kitchen'),
(7, 3, 'footwear', 'Footwear'),
(8, NULL, 'sports', 'Sports & Outdoors'),
(9, 8, 'cycling', 'Cycling'),
(10, 2, 'decor', 'Decor');

INSERT INTO customers (customer_uuid, email, phone, first_name, last_name, birth_date, signup_ip, marketing_opt_in) VALUES
('a1000001-0000-4000-8000-000000000001', 'cust01.demo@example.invalid', '+905532000001', 'Ada', 'Yildiz', '1991-04-12', INET6_ATON('192.0.2.1'), 1),
('a1000001-0000-4000-8000-000000000002', 'cust02.demo@example.invalid', '+905532000002', 'Bora', 'Acar', '1987-08-03', INET6_ATON('192.0.2.2'), 0),
('a1000001-0000-4000-8000-000000000003', 'cust03.demo@example.invalid', '+905532000003', 'Canan', 'Erdem', '1995-01-27', INET6_ATON('192.0.2.3'), 1),
('a1000001-0000-4000-8000-000000000004', 'cust04.demo@example.invalid', '+905532000004', 'Derya', 'Kilic', '1989-11-19', INET6_ATON('192.0.2.4'), 0),
('a1000001-0000-4000-8000-000000000005', 'cust05.demo@example.invalid', '+905532000005', 'Emre', 'Tas', '1993-06-05', INET6_ATON('192.0.2.5'), 1),
('a1000001-0000-4000-8000-000000000006', 'cust06.demo@example.invalid', '+905532000006', 'Filiz', 'Nur', '1984-02-14', INET6_ATON('192.0.2.6'), 0),
('a1000001-0000-4000-8000-000000000007', 'cust07.demo@example.invalid', '+905532000007', 'Gokhan', 'Sari', '1998-09-30', INET6_ATON('192.0.2.7'), 1),
('a1000001-0000-4000-8000-000000000008', 'cust08.demo@example.invalid', '+905532000008', 'Hande', 'Vural', '1990-12-08', INET6_ATON('192.0.2.8'), 0),
('a1000001-0000-4000-8000-000000000009', 'cust09.demo@example.invalid', '+905532000009', 'Ilker', 'Bayram', '1986-07-22', INET6_ATON('192.0.2.9'), 1),
('a1000001-0000-4000-8000-000000000010', 'cust10.demo@example.invalid', '+905532000010', 'Janset', 'Oz', '1992-03-16', INET6_ATON('192.0.2.10'), 0),
('a1000001-0000-4000-8000-000000000011', 'cust11.demo@example.invalid', '+905532000011', 'Kaan', 'Demirci', '1996-05-01', INET6_ATON('192.0.2.11'), 1),
('a1000001-0000-4000-8000-000000000012', 'cust12.demo@example.invalid', '+905532000012', 'Leyla', 'Horasan', '1988-10-10', INET6_ATON('192.0.2.12'), 0),
('a1000001-0000-4000-8000-000000000013', 'cust13.demo@example.invalid', '+905532000013', 'Murat', 'Igci', '1994-08-28', INET6_ATON('192.0.2.13'), 1),
('a1000001-0000-4000-8000-000000000014', 'cust14.demo@example.invalid', '+905532000014', 'Nihan', 'Ucar', '1983-01-05', INET6_ATON('192.0.2.14'), 0),
('a1000001-0000-4000-8000-000000000015', 'cust15.demo@example.invalid', '+905532000015', 'Oguz', 'Pekin', '1999-04-18', INET6_ATON('192.0.2.15'), 1),
('a1000001-0000-4000-8000-000000000016', 'cust16.demo@example.invalid', '+905532000016', 'Pinar', 'Altun', '1991-07-07', INET6_ATON('192.0.2.16'), 0),
('a1000001-0000-4000-8000-000000000017', 'cust17.demo@example.invalid', '+905532000017', 'Rana', 'Cetin', '1985-12-24', INET6_ATON('192.0.2.17'), 1),
('a1000001-0000-4000-8000-000000000018', 'cust18.demo@example.invalid', '+905532000018', 'Serkan', 'Bulut', '1997-02-11', INET6_ATON('192.0.2.18'), 0),
('a1000001-0000-4000-8000-000000000019', 'cust19.demo@example.invalid', '+905532000019', 'Tugce', 'Ak', '1990-06-29', INET6_ATON('192.0.2.19'), 1),
('a1000001-0000-4000-8000-000000000020', 'cust20.demo@example.invalid', '+905532000020', 'Ufuk', 'Sen', '1982-09-09', INET6_ATON('192.0.2.20'), 0);

INSERT INTO addresses (customer_id, label, line1, line2, city, postal_code, country_code, phone, is_default) VALUES
(1, 'home', 'Demo Mah. Ornek Sok. No:1', 'Daire 3', 'Istanbul', '34000', 'TR', '+905532000001', 1),
(2, 'home', 'Test Cad. 42', NULL, 'Ankara', '06000', 'TR', '+905532000002', 1),
(3, 'office', 'Is Merkezi Kat 5', NULL, 'Izmir', '35000', 'TR', '+905532000003', 1),
(4, 'home', 'Sample Bulvari 18', 'Blok B', 'Bursa', '16000', 'TR', '+905532000004', 1),
(5, 'home', 'Lara Cad. 7', NULL, 'Antalya', '07000', 'TR', '+905532000005', 1),
(6, 'home', 'Beşiktaş Sok. 99', NULL, 'Istanbul', '34100', 'TR', '+905532000006', 1),
(7, 'home', 'Kadıköy Mah. 12', NULL, 'Istanbul', '34200', 'TR', '+905532000007', 1),
(8, 'home', 'Çankaya Apt. 4', NULL, 'Ankara', '06100', 'TR', '+905532000008', 1),
(9, 'home', 'Karşıyaka Cad. 3', NULL, 'Izmir', '35200', 'TR', '+905532000009', 1),
(10, 'home', 'Şişli Cad. 55', NULL, 'Istanbul', '34300', 'TR', '+905532000010', 1),
(11, 'home', 'İzmit Sok. 21', NULL, 'Kocaeli', '41000', 'TR', '+905532000011', 1),
(12, 'home', 'Üsküdar Mah. 8', NULL, 'Istanbul', '34400', 'TR', '+905532000012', 1),
(13, 'home', 'Yenimahalle Bul. 66', NULL, 'Ankara', '06200', 'TR', '+905532000013', 1),
(14, 'home', 'Bornova Cad. 2', NULL, 'Izmir', '35300', 'TR', '+905532000014', 1),
(15, 'home', 'Bakırköy Sok. 14', NULL, 'Istanbul', '34500', 'TR', '+905532000015', 1),
(16, 'home', 'Nilüfer Mah. 31', NULL, 'Bursa', '16100', 'TR', '+905532000016', 1),
(17, 'home', 'Muratpaşa Yolu 9', NULL, 'Antalya', '07100', 'TR', '+905532000017', 1),
(18, 'home', 'Ataşehir Plaza 101', NULL, 'Istanbul', '34600', 'TR', '+905532000018', 1),
(19, 'home', 'Keçiören Sok. 44', NULL, 'Ankara', '06300', 'TR', '+905532000019', 1),
(20, 'home', 'Buca Mah. 77', NULL, 'Izmir', '35400', 'TR', '+905532000020', 1);

INSERT INTO products (category_id, sku, name, description, unit_price, stock_qty) VALUES
(4, 'AUD-001', 'Wireless earbuds', 'Bluetooth earbuds', 1299.00, 120),
(4, 'AUD-002', 'Over-ear headphones', 'Noise cancelling headphones', 2499.00, 45),
(5, 'CMP-001', 'USB-C hub 7-in-1', 'Multiport USB-C hub', 899.00, 200),
(5, 'CMP-002', 'Mechanical keyboard', 'RGB mechanical keyboard', 1799.00, 80),
(5, 'CMP-003', '27-inch monitor', 'QHD monitor', 8999.00, 25),
(6, 'KIT-001', 'Ceramic mug set', 'Set of 4 mugs', 349.00, 300),
(6, 'KIT-002', 'Electric kettle', '1.7L kettle', 799.00, 90),
(10, 'DEC-001', 'Scented candle', 'Decor demo candle', 199.00, 500),
(7, 'SHO-001', 'Running shoes 42', 'Demo footwear size 42', 1599.00, 60),
(7, 'SHO-002', 'Casual sneakers 40', 'Demo sneakers size 40', 1299.00, 75),
(9, 'CYC-001', 'Bike helmet M', 'Cycling demo helmet', 699.00, 110),
(9, 'CYC-002', 'Water bottle 750ml', 'Sports demo bottle', 149.00, 400),
(8, 'SPT-001', 'Yoga mat', 'Demo fitness mat', 449.00, 150),
(8, 'SPT-002', 'Resistance bands set', 'Demo band set', 299.00, 220),
(1, 'ELC-001', 'Smart plug 2-pack', 'Demo IoT plugs', 599.00, 180),
(2, 'HOM-001', 'Throw blanket', 'Demo home textile', 549.00, 95),
(3, 'FAS-001', 'Cotton t-shirt L', 'Demo apparel', 249.00, 350),
(3, 'FAS-002', 'Denim jacket M', 'Demo outerwear', 899.00, 40),
(4, 'AUD-003', 'Portable speaker', 'Bluetooth demo speaker', 999.00, 70),
(5, 'CMP-004', 'Webcam HD', 'Demo video camera', 649.00, 130);

INSERT INTO orders (customer_id, order_number, status, subtotal, shipping_fee, tax_amount, total_amount, placed_at, client_ip) VALUES
(1, 'ORD-20260701-0001', 'delivered', 1299.00, 49.00, 233.82, 1581.82, '2026-07-01 10:15:00', INET6_ATON('192.0.2.101')),
(2, 'ORD-20260702-0002', 'delivered', 2499.00, 0.00, 449.82, 2948.82, '2026-07-02 14:30:00', INET6_ATON('192.0.2.102')),
(3, 'ORD-20260703-0003', 'shipped', 1799.00, 49.00, 332.82, 2180.82, '2026-07-03 09:00:00', INET6_ATON('192.0.2.103')),
(4, 'ORD-20260704-0004', 'paid', 899.00, 29.00, 167.04, 1095.04, '2026-07-04 11:45:00', INET6_ATON('192.0.2.104')),
(5, 'ORD-20260705-0005', 'delivered', 349.00, 29.00, 68.04, 446.04, '2026-07-05 16:20:00', INET6_ATON('192.0.2.105')),
(6, 'ORD-20260706-0006', 'cancelled', 799.00, 0.00, 0.00, 799.00, '2026-07-06 08:10:00', INET6_ATON('192.0.2.106')),
(7, 'ORD-20260707-0007', 'delivered', 1599.00, 49.00, 296.82, 1944.82, '2026-07-07 19:00:00', INET6_ATON('192.0.2.107')),
(8, 'ORD-20260708-0008', 'refunded', 1299.00, 49.00, 233.82, 1581.82, '2026-07-08 12:00:00', INET6_ATON('192.0.2.108')),
(9, 'ORD-20260709-0009', 'delivered', 699.00, 29.00, 131.04, 859.04, '2026-07-09 13:30:00', INET6_ATON('192.0.2.109')),
(10, 'ORD-20260710-0010', 'shipped', 449.00, 29.00, 86.04, 564.04, '2026-07-10 17:45:00', INET6_ATON('192.0.2.110')),
(11, 'ORD-20260711-0011', 'delivered', 8999.00, 0.00, 1619.82, 10618.82, '2026-07-11 10:00:00', INET6_ATON('192.0.2.111')),
(12, 'ORD-20260712-0012', 'paid', 598.00, 29.00, 112.86, 739.86, '2026-07-12 15:15:00', INET6_ATON('192.0.2.112')),
(13, 'ORD-20260713-0013', 'delivered', 249.00, 29.00, 50.04, 328.04, '2026-07-13 09:30:00', INET6_ATON('192.0.2.113')),
(14, 'ORD-20260714-0014', 'pending', 899.00, 49.00, 170.64, 1118.64, '2026-07-14 20:00:00', INET6_ATON('192.0.2.114')),
(15, 'ORD-20260715-0015', 'delivered', 999.00, 49.00, 188.64, 1236.64, '2026-07-15 11:11:00', INET6_ATON('192.0.2.115')),
(16, 'ORD-20260716-0016', 'shipped', 549.00, 29.00, 104.04, 682.04, '2026-07-16 14:22:00', INET6_ATON('192.0.2.116')),
(17, 'ORD-20260717-0017', 'delivered', 149.00, 29.00, 32.04, 210.04, '2026-07-17 08:08:00', INET6_ATON('192.0.2.117')),
(18, 'ORD-20260718-0018', 'delivered', 649.00, 29.00, 122.04, 800.04, '2026-07-18 16:40:00', INET6_ATON('192.0.2.118')),
(19, 'ORD-20260719-0019', 'paid', 299.00, 29.00, 59.04, 387.04, '2026-07-19 12:12:00', INET6_ATON('192.0.2.119')),
(20, 'ORD-20260720-0020', 'delivered', 1798.00, 49.00, 332.64, 2179.64, '2026-07-20 18:30:00', INET6_ATON('192.0.2.120'));

INSERT INTO order_items (order_id, product_id, quantity, unit_price, line_total) VALUES
(1, 1, 1, 1299.00, 1299.00),
(2, 2, 1, 2499.00, 2499.00),
(3, 4, 1, 1799.00, 1799.00),
(4, 3, 1, 899.00, 899.00),
(5, 6, 1, 349.00, 349.00),
(6, 7, 1, 799.00, 799.00),
(7, 9, 1, 1599.00, 1599.00),
(8, 10, 1, 1299.00, 1299.00),
(9, 11, 1, 699.00, 699.00),
(10, 13, 1, 449.00, 449.00),
(11, 5, 1, 8999.00, 8999.00),
(12, 15, 1, 599.00, 599.00),
(12, 12, 1, 149.00, 149.00),
(13, 17, 1, 249.00, 249.00),
(14, 18, 1, 899.00, 899.00),
(15, 19, 1, 999.00, 999.00),
(16, 16, 1, 549.00, 549.00),
(17, 12, 1, 149.00, 149.00),
(18, 20, 1, 649.00, 649.00),
(19, 14, 1, 299.00, 299.00),
(20, 4, 1, 1799.00, 1799.00);

INSERT INTO payments (order_id, payment_method, status, amount, card_last4, cardholder_name, iban, processor_ref, paid_at) VALUES
(1, 'card', 'captured', 1581.82, '4242', 'ADA YILDIZ', NULL, 'pay_demo_001', '2026-07-01 10:16:00'),
(2, 'card', 'captured', 2948.82, '1111', 'BORA ACAR', NULL, 'pay_demo_002', '2026-07-02 14:31:00'),
(3, 'card', 'captured', 2180.82, '5555', 'CANAN ERDEM', NULL, 'pay_demo_003', '2026-07-03 09:01:00'),
(4, 'wallet', 'captured', 1095.04, NULL, NULL, NULL, 'pay_demo_004', '2026-07-04 11:46:00'),
(5, 'card', 'captured', 446.04, '0005', 'EMRE TAS', NULL, 'pay_demo_005', '2026-07-05 16:21:00'),
(6, 'card', 'failed', 799.00, '9999', 'FILIZ NUR', NULL, 'pay_demo_006', NULL),
(7, 'card', 'captured', 1944.82, '4242', 'GOKHAN SARI', NULL, 'pay_demo_007', '2026-07-07 19:01:00'),
(8, 'card', 'refunded', 1581.82, '4242', 'HANDE VURAL', NULL, 'pay_demo_008', '2026-07-08 12:01:00'),
(9, 'card', 'captured', 859.04, '1881', 'ILKER BAYRAM', NULL, 'pay_demo_009', '2026-07-09 13:31:00'),
(10, 'card', 'captured', 564.04, '2222', 'JANSET OZ', NULL, 'pay_demo_010', '2026-07-10 17:46:00'),
(11, 'bank_transfer', 'captured', 10618.82, NULL, 'KAAN DEMIRCI', 'TR330006100519786457841326', 'pay_demo_011', '2026-07-11 10:30:00'),
(12, 'card', 'captured', 739.86, '3333', 'LEYLA HORASAN', NULL, 'pay_demo_012', '2026-07-12 15:16:00'),
(13, 'card', 'captured', 328.04, '4444', 'MURAT IGCI', NULL, 'pay_demo_013', '2026-07-13 09:31:00'),
(14, 'card', 'authorized', 1118.64, '5555', 'NIHAN UCAR', NULL, 'pay_demo_014', NULL),
(15, 'card', 'captured', 1236.64, '6666', 'OGUZ PEKIN', NULL, 'pay_demo_015', '2026-07-15 11:12:00'),
(16, 'card', 'captured', 682.04, '7777', 'PINAR ALTUN', NULL, 'pay_demo_016', '2026-07-16 14:23:00'),
(17, 'wallet', 'captured', 210.04, NULL, NULL, NULL, 'pay_demo_017', '2026-07-17 08:09:00'),
(18, 'card', 'captured', 800.04, '8888', 'SERKAN BULUT', NULL, 'pay_demo_018', '2026-07-18 16:41:00'),
(19, 'card', 'captured', 387.04, '9999', 'TUGCE AK', NULL, 'pay_demo_019', '2026-07-19 12:13:00'),
(20, 'card', 'captured', 2179.64, '1212', 'UFUK SEN', NULL, 'pay_demo_020', '2026-07-20 18:31:00');

INSERT INTO shipments (order_id, address_id, carrier_code, tracking_number, status, shipped_at, delivered_at) VALUES
(1, 1, 'DEMO_CARGO', 'TRK-DEMO-000001', 'delivered', '2026-07-02 08:00:00', '2026-07-04 14:00:00'),
(2, 2, 'DEMO_CARGO', 'TRK-DEMO-000002', 'delivered', '2026-07-03 10:00:00', '2026-07-05 11:30:00'),
(3, 3, 'FAST_POST', 'TRK-DEMO-000003', 'in_transit', '2026-07-04 09:00:00', NULL),
(5, 5, 'DEMO_CARGO', 'TRK-DEMO-000004', 'delivered', '2026-07-06 07:00:00', '2026-07-08 16:00:00'),
(7, 7, 'DEMO_CARGO', 'TRK-DEMO-000005', 'delivered', '2026-07-08 12:00:00', '2026-07-10 10:00:00'),
(9, 9, 'FAST_POST', 'TRK-DEMO-000006', 'delivered', '2026-07-10 08:00:00', '2026-07-12 09:00:00'),
(10, 10, 'DEMO_CARGO', 'TRK-DEMO-000007', 'out_for_delivery', '2026-07-11 14:00:00', NULL),
(11, 11, 'HEAVY_FREIGHT', 'TRK-DEMO-000008', 'delivered', '2026-07-12 09:00:00', '2026-07-14 18:00:00'),
(13, 13, 'DEMO_CARGO', 'TRK-DEMO-000009', 'delivered', '2026-07-14 11:00:00', '2026-07-16 13:00:00'),
(15, 15, 'DEMO_CARGO', 'TRK-DEMO-000010', 'delivered', '2026-07-16 10:00:00', '2026-07-18 15:00:00'),
(16, 16, 'FAST_POST', 'TRK-DEMO-000011', 'in_transit', '2026-07-17 08:00:00', NULL),
(17, 17, 'DEMO_CARGO', 'TRK-DEMO-000012', 'delivered', '2026-07-18 07:00:00', '2026-07-19 12:00:00'),
(18, 18, 'DEMO_CARGO', 'TRK-DEMO-000013', 'delivered', '2026-07-19 09:00:00', '2026-07-21 11:00:00'),
(20, 20, 'DEMO_CARGO', 'TRK-DEMO-000014', 'delivered', '2026-07-21 08:00:00', '2026-07-23 17:00:00');

SET FOREIGN_KEY_CHECKS = 1;

GRANT SELECT, INSERT, UPDATE, DELETE ON ecommerce.* TO 'shop'@'%';
GRANT SHOW VIEW ON ecommerce.* TO 'shop'@'%';
FLUSH PRIVILEGES;
