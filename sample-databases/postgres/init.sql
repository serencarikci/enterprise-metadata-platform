

SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE passengers (
    passenger_id       BIGSERIAL PRIMARY KEY,
    external_ref       VARCHAR(32)  NOT NULL,
    first_name         VARCHAR(80)  NOT NULL,
    last_name          VARCHAR(80)  NOT NULL,
    email              VARCHAR(255) NOT NULL,
    phone              VARCHAR(32)  NOT NULL,
    birth_date         DATE         NOT NULL,
    registration_ip    INET,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_passengers_external_ref UNIQUE (external_ref),
    CONSTRAINT uq_passengers_email UNIQUE (email)
);

COMMENT ON TABLE passengers IS 'Registered transit riders.';
COMMENT ON COLUMN passengers.email IS 'PII: contact email for notifications.';
COMMENT ON COLUMN passengers.phone IS 'PII: mobile contact number.';
COMMENT ON COLUMN passengers.birth_date IS 'PII: date of birth for concession eligibility.';
COMMENT ON COLUMN passengers.registration_ip IS 'PII: client IP captured at signup.';

CREATE TABLE payment_accounts (
    payment_account_id BIGSERIAL PRIMARY KEY,
    passenger_id       BIGINT       NOT NULL REFERENCES passengers (passenger_id) ON DELETE CASCADE,
    iban               VARCHAR(34)  NOT NULL,
    account_status     VARCHAR(20)  NOT NULL DEFAULT 'active'
        CHECK (account_status IN ('active', 'suspended', 'closed')),
    balance_minor      BIGINT       NOT NULL DEFAULT 0 CHECK (balance_minor >= 0),
    currency_code      CHAR(3)      NOT NULL DEFAULT 'TRY',
    opened_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_payment_accounts_iban UNIQUE (iban)
);

COMMENT ON TABLE payment_accounts IS 'Linked bank-style accounts for top-ups and refunds.';
COMMENT ON COLUMN payment_accounts.iban IS 'PII/financial: International Bank Account Number.';

CREATE TABLE fare_products (
    fare_product_id BIGSERIAL PRIMARY KEY,
    product_code    VARCHAR(20)  NOT NULL,
    product_name    VARCHAR(120) NOT NULL,
    price_minor     INTEGER      NOT NULL CHECK (price_minor >= 0),
    valid_days      INTEGER      NOT NULL DEFAULT 1 CHECK (valid_days > 0),
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_fare_products_code UNIQUE (product_code)
);

COMMENT ON TABLE fare_products IS 'Ticket and pass products sold on the network.';

CREATE TABLE cards (
    card_id            BIGSERIAL PRIMARY KEY,
    passenger_id       BIGINT       NOT NULL REFERENCES passengers (passenger_id) ON DELETE RESTRICT,
    payment_account_id BIGINT       REFERENCES payment_accounts (payment_account_id) ON DELETE SET NULL,
    card_uid           VARCHAR(64)  NOT NULL,
    media_type         VARCHAR(20)  NOT NULL DEFAULT 'mifare'
        CHECK (media_type IN ('mifare', 'mobile_token', 'qr')),
    status             VARCHAR(20)  NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'blocked', 'expired', 'lost')),
    issued_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    expires_at         DATE,
    CONSTRAINT uq_cards_uid UNIQUE (card_uid)
);

COMMENT ON TABLE cards IS 'Smart cards and virtual tokens bound to passengers.';

CREATE TABLE card_transactions (
    transaction_id   BIGSERIAL PRIMARY KEY,
    card_id          BIGINT       NOT NULL REFERENCES cards (card_id) ON DELETE RESTRICT,
    fare_product_id  BIGINT       REFERENCES fare_products (fare_product_id) ON DELETE SET NULL,
    amount_minor     INTEGER      NOT NULL,
    txn_type         VARCHAR(20)  NOT NULL
        CHECK (txn_type IN ('tap', 'top_up', 'refund', 'penalty')),
    occurred_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    stop_code        VARCHAR(16),
    validator_serial VARCHAR(32)
);

COMMENT ON TABLE card_transactions IS 'Fare collection and wallet movements.';

CREATE INDEX idx_card_transactions_card_occurred ON card_transactions (card_id, occurred_at DESC);
CREATE INDEX idx_card_transactions_occurred ON card_transactions (occurred_at);

CREATE TABLE routes (
    route_id   BIGSERIAL PRIMARY KEY,
    route_code VARCHAR(16)  NOT NULL,
    route_name VARCHAR(120) NOT NULL,
    route_type VARCHAR(20)  NOT NULL
        CHECK (route_type IN ('bus', 'metro', 'tram', 'ferry')),
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_routes_code UNIQUE (route_code)
);

COMMENT ON TABLE routes IS 'Scheduled service lines.';

CREATE TABLE stops (
    stop_id   BIGSERIAL PRIMARY KEY,
    stop_code VARCHAR(16)  NOT NULL,
    stop_name VARCHAR(160) NOT NULL,
    latitude  NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    zone_id   SMALLINT     NOT NULL DEFAULT 1,
    CONSTRAINT uq_stops_code UNIQUE (stop_code)
);

COMMENT ON TABLE stops IS 'Physical stop or station locations.';

CREATE TABLE vehicles (
    vehicle_id    BIGSERIAL PRIMARY KEY,
    fleet_number  VARCHAR(16) NOT NULL,
    vehicle_type  VARCHAR(20) NOT NULL
        CHECK (vehicle_type IN ('bus', 'metro_train', 'tram', 'ferry')),
    capacity      SMALLINT    NOT NULL CHECK (capacity > 0),
    in_service    BOOLEAN     NOT NULL DEFAULT TRUE,
    commissioned  DATE,
    CONSTRAINT uq_vehicles_fleet UNIQUE (fleet_number)
);

COMMENT ON TABLE vehicles IS 'Rolling stock assigned to trips.';

CREATE TABLE trips (
    trip_id      BIGSERIAL PRIMARY KEY,
    route_id     BIGINT      NOT NULL REFERENCES routes (route_id) ON DELETE RESTRICT,
    vehicle_id   BIGINT      REFERENCES vehicles (vehicle_id) ON DELETE SET NULL,
    service_date DATE        NOT NULL,
    trip_code    VARCHAR(24) NOT NULL,
    headsign     VARCHAR(120),
    CONSTRAINT uq_trips_code_date UNIQUE (trip_code, service_date)
);

COMMENT ON TABLE trips IS 'Daily instances of route service.';

CREATE INDEX idx_trips_service_date ON trips (service_date);

CREATE TABLE trip_stop_times (
    trip_stop_time_id BIGSERIAL PRIMARY KEY,
    trip_id           BIGINT    NOT NULL REFERENCES trips (trip_id) ON DELETE CASCADE,
    stop_id           BIGINT    NOT NULL REFERENCES stops (stop_id) ON DELETE RESTRICT,
    sequence_num      SMALLINT  NOT NULL CHECK (sequence_num > 0),
    arrival_time      TIME      NOT NULL,
    departure_time    TIME     NOT NULL,
    CONSTRAINT uq_trip_stop_seq UNIQUE (trip_id, sequence_num),
    CONSTRAINT uq_trip_stop UNIQUE (trip_id, stop_id)
);

COMMENT ON TABLE trip_stop_times IS 'Stop sequence and timetable for each trip.';

CREATE TABLE validators (
    validator_id   BIGSERIAL PRIMARY KEY,
    device_serial  VARCHAR(32) NOT NULL,
    stop_id        BIGINT      REFERENCES stops (stop_id) ON DELETE SET NULL,
    installed_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status         VARCHAR(20) NOT NULL DEFAULT 'online'
        CHECK (status IN ('online', 'offline', 'maintenance')),
    CONSTRAINT uq_validators_serial UNIQUE (device_serial)
);

COMMENT ON TABLE validators IS 'Fixed fare validators at stops or gates.';

CREATE TABLE devices (
    device_id          BIGSERIAL PRIMARY KEY,
    validator_id       BIGINT      REFERENCES validators (validator_id) ON DELETE SET NULL,
    vehicle_id         BIGINT      REFERENCES vehicles (vehicle_id) ON DELETE SET NULL,
    device_type        VARCHAR(24) NOT NULL
        CHECK (device_type IN ('validator', 'onboard_unit', 'gate_reader')),
    firmware_version   VARCHAR(32),
    ip_address         INET,
    last_seen_at       TIMESTAMPTZ,
    CONSTRAINT chk_devices_parent CHECK (validator_id IS NOT NULL OR vehicle_id IS NOT NULL)
);

COMMENT ON TABLE devices IS 'Network-connected field hardware.';
COMMENT ON COLUMN devices.ip_address IS 'PII/ops: last known management IP.';

CREATE INDEX idx_devices_ip ON devices (ip_address);

CREATE TABLE telemetry_events (
    telemetry_id   BIGSERIAL PRIMARY KEY,
    device_id      BIGINT       NOT NULL REFERENCES devices (device_id) ON DELETE CASCADE,
    event_type     VARCHAR(40)  NOT NULL,
    payload_json   JSONB        NOT NULL DEFAULT '{}',
    source_ip      INET,
    recorded_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE telemetry_events IS 'Device health and usage telemetry stream.';
COMMENT ON COLUMN telemetry_events.source_ip IS 'PII/ops: source IP of the telemetry upload.';

CREATE INDEX idx_telemetry_device_time ON telemetry_events (device_id, recorded_at DESC);
CREATE INDEX idx_telemetry_event_type ON telemetry_events (event_type);

CREATE OR REPLACE VIEW v_daily_fare_revenue AS
SELECT
    DATE(ct.occurred_at AT TIME ZONE 'Europe/Istanbul') AS revenue_date,
    ct.txn_type,
    COUNT(*) AS transaction_count,
    SUM(ct.amount_minor) AS total_minor
FROM card_transactions ct
WHERE ct.txn_type IN ('tap', 'top_up', 'penalty')
GROUP BY 1, 2
ORDER BY 1 DESC, 2;

COMMENT ON VIEW v_daily_fare_revenue IS 'Aggregated fare revenue by calendar day and transaction type.';

CREATE OR REPLACE VIEW v_passenger_wallet_summary AS
SELECT
    p.passenger_id,
    p.external_ref,
    p.email,
    COUNT(DISTINCT c.card_id) AS card_count,
    COALESCE(SUM(pa.balance_minor), 0) AS total_balance_minor,
    MAX(ct.occurred_at) AS last_transaction_at
FROM passengers p
LEFT JOIN payment_accounts pa ON pa.passenger_id = p.passenger_id
LEFT JOIN cards c ON c.passenger_id = p.passenger_id
LEFT JOIN card_transactions ct ON ct.card_id = c.card_id
GROUP BY p.passenger_id, p.external_ref, p.email;

COMMENT ON VIEW v_passenger_wallet_summary IS 'Passenger-level card and balance rollup.';

INSERT INTO passengers (external_ref, first_name, last_name, email, phone, birth_date, registration_ip) VALUES
('PAX-00001', 'Aylin', 'Demir', 'aylin.demir.demo@example.invalid', '+905551000001', '1992-03-14', '192.0.2.10'),
('PAX-00002', 'Burak', 'Yilmaz', 'burak.yilmaz.demo@example.invalid', '+905551000002', '1988-07-22', '192.0.2.11'),
('PAX-00003', 'Cem', 'Kaya', 'cem.kaya.demo@example.invalid', '+905551000003', '1995-11-05', '192.0.2.12'),
('PAX-00004', 'Deniz', 'Arslan', 'deniz.arslan.demo@example.invalid', '+905551000004', '1990-01-30', '192.0.2.13'),
('PAX-00005', 'Ece', 'Sahin', 'ece.sahin.demo@example.invalid', '+905551000005', '1985-09-18', '192.0.2.14'),
('PAX-00006', 'Furkan', 'Ozturk', 'furkan.ozturk.demo@example.invalid', '+905551000006', '1998-04-02', '192.0.2.15'),
('PAX-00007', 'Gizem', 'Aydin', 'gizem.aydin.demo@example.invalid', '+905551000007', '1993-12-25', '192.0.2.16'),
('PAX-00008', 'Hakan', 'Celik', 'hakan.celik.demo@example.invalid', '+905551000008', '1987-06-11', '192.0.2.17'),
('PAX-00009', 'Ipek', 'Polat', 'ipek.polat.demo@example.invalid', '+905551000009', '2000-08-08', '192.0.2.18'),
('PAX-00010', 'Jale', 'Ergin', 'jale.ergin.demo@example.invalid', '+905551000010', '1991-02-17', '192.0.2.19'),
('PAX-00011', 'Kerem', 'Aksoy', 'kerem.aksoy.demo@example.invalid', '+905551000011', '1984-10-03', '192.0.2.20'),
('PAX-00012', 'Lale', 'Unal', 'lale.unal.demo@example.invalid', '+905551000012', '1996-05-29', '192.0.2.21'),
('PAX-00013', 'Mert', 'Gunes', 'mert.gunes.demo@example.invalid', '+905551000013', '1989-03-07', '192.0.2.22'),
('PAX-00014', 'Naz', 'Koc', 'naz.koc.demo@example.invalid', '+905551000014', '1994-07-19', '192.0.2.23'),
('PAX-00015', 'Okan', 'Tekin', 'okan.tekin.demo@example.invalid', '+905551000015', '1982-11-28', '192.0.2.24'),
('PAX-00016', 'Pelin', 'Duran', 'pelin.duran.demo@example.invalid', '+905551000016', '1997-01-09', '192.0.2.25'),
('PAX-00017', 'Riza', 'Bozkurt', 'riza.bozkurt.demo@example.invalid', '+905551000017', '1986-04-21', '192.0.2.26'),
('PAX-00018', 'Selin', 'Karaca', 'selin.karaca.demo@example.invalid', '+905551000018', '1999-09-13', '192.0.2.27'),
('PAX-00019', 'Tarik', 'Mutlu', 'tarik.mutlu.demo@example.invalid', '+905551000019', '1992-12-01', '192.0.2.28'),
('PAX-00020', 'Umut', 'Sezer', 'umut.sezer.demo@example.invalid', '+905551000020', '1983-08-16', '192.0.2.29');

INSERT INTO payment_accounts (passenger_id, iban, account_status, balance_minor) VALUES
(1, 'TR330006100519786457841326', 'active', 12500),
(2, 'TR760006200519786457841327', 'active', 8300),
(3, 'TR450006300519786457841328', 'active', 15000),
(4, 'TR120006400519786457841329', 'suspended', 200),
(5, 'TR890006500519786457841330', 'active', 4200),
(6, 'TR560006600519786457841331', 'active', 9900),
(7, 'TR230006700519786457841332', 'active', 7600),
(8, 'TR980006800519786457841333', 'closed', 0),
(9, 'TR650006900519786457841334', 'active', 3100),
(10, 'TR320007000519786457841335', 'active', 5400),
(11, 'TR780007100519786457841336', 'active', 11200),
(12, 'TR450007200519786457841337', 'active', 6800),
(13, 'TR120007300519786457841338', 'active', 9100),
(14, 'TR890007400519786457841339', 'active', 2500),
(15, 'TR560007500519786457841340', 'active', 13400),
(16, 'TR230007600519786457841341', 'active', 4700),
(17, 'TR980007700519786457841342', 'active', 6200),
(18, 'TR650007800519786457841343', 'active', 8800),
(19, 'TR320007900519786457841344', 'active', 3900),
(20, 'TR780008000519786457841345', 'active', 10100);

INSERT INTO fare_products (product_code, product_name, price_minor, valid_days) VALUES
('SINGLE', 'Single ride', 3500, 1),
('DAYPASS', '24-hour pass', 12000, 1),
('WEEKLY', '7-day pass', 45000, 7),
('MONTHLY', '30-day pass', 150000, 30),
('STUDENT', 'Student single', 2500, 1),
('AIRPORT', 'Airport express', 8500, 1),
('NIGHT', 'Night owl single', 4000, 1),
('FAMILY', 'Family day pass', 20000, 1),
('BIKE', 'Bike + transit combo', 5000, 1),
('PARK', 'Park & ride day', 9000, 1);

INSERT INTO cards (passenger_id, payment_account_id, card_uid, media_type, status, expires_at) VALUES
(1, 1, 'UID-A1B2C3D4E5F6', 'mifare', 'active', '2028-12-31'),
(2, 2, 'UID-B2C3D4E5F6A1', 'mifare', 'active', '2028-06-30'),
(3, 3, 'UID-C3D4E5F6A1B2', 'mobile_token', 'active', '2027-03-15'),
(4, 4, 'UID-D4E5F6A1B2C3', 'mifare', 'blocked', '2026-01-01'),
(5, 5, 'UID-E5F6A1B2C3D4', 'qr', 'active', '2027-11-20'),
(6, 6, 'UID-F6A1B2C3D4E5', 'mifare', 'active', '2029-02-28'),
(7, 7, 'UID-1A2B3C4D5E6F', 'mobile_token', 'active', '2028-09-10'),
(8, 8, 'UID-2B3C4D5E6F1A', 'mifare', 'expired', '2024-05-01'),
(9, 9, 'UID-3C4D5E6F1A2B', 'mifare', 'active', '2028-04-04'),
(10, 10, 'UID-4D5E6F1A2B3C', 'qr', 'active', '2027-07-07'),
(11, 11, 'UID-5E6F1A2B3C4D', 'mifare', 'active', '2028-10-10'),
(12, 12, 'UID-6F1A2B3C4D5E', 'mobile_token', 'active', '2029-01-01'),
(13, 13, 'UID-7A8B9C0D1E2F', 'mifare', 'lost', '2028-08-08'),
(14, 14, 'UID-8B9C0D1E2F3A', 'mifare', 'active', '2027-12-12'),
(15, 15, 'UID-9C0D1E2F3A4B', 'qr', 'active', '2028-03-03'),
(16, 16, 'UID-0D1E2F3A4B5C', 'mifare', 'active', '2029-06-06'),
(17, 17, 'UID-1E2F3A4B5C6D', 'mobile_token', 'active', '2028-05-05'),
(18, 18, 'UID-2F3A4B5C6D7E', 'mifare', 'active', '2027-02-02'),
(19, 19, 'UID-3A4B5C6D7E8F', 'mifare', 'active', '2028-11-11'),
(20, 20, 'UID-4B5C6D7E8F9A', 'qr', 'active', '2029-04-04');

INSERT INTO routes (route_code, route_name, route_type) VALUES
('M1', 'Metro Line M1', 'metro'),
('M2', 'Metro Line M2', 'metro'),
('T1', 'Tram T1 Kadikoy', 'tram'),
('B12', 'Bus 12 Airport Shuttle', 'bus'),
('B34', 'Bus 34 Ring Road', 'bus'),
('B55', 'Bus 55 University', 'bus'),
('F1', 'Ferry Kadikoy-Eminonu', 'ferry'),
('F2', 'Ferry Bostanci-Princes', 'ferry'),
('T4', 'Tram T4 Topkapi', 'tram'),
('B90', 'Bus 90 Night Line', 'bus');

INSERT INTO stops (stop_code, stop_name, latitude, longitude, zone_id) VALUES
('STP-001', 'Kadikoy Pier', 40.990900, 29.023300, 1),
('STP-002', 'Eminonu Square', 41.017500, 28.974400, 1),
('STP-003', 'Taksim Square', 41.036900, 28.985000, 1),
('STP-004', 'Levent Metro', 41.081200, 29.011800, 2),
('STP-005', 'Airport Terminal', 41.275300, 28.751900, 3),
('STP-006', 'University Gate', 41.105600, 29.021400, 2),
('STP-007', 'Bostanci Pier', 40.963100, 29.093400, 1),
('STP-008', 'Topkapi Hub', 41.018600, 28.919700, 1),
('STP-009', 'Besiktas Pier', 41.042200, 29.006700, 1),
('STP-010', 'Uskudar Square', 41.025600, 29.015600, 1),
('STP-011', 'Mecidiyekoy', 41.067100, 28.994700, 2),
('STP-012', 'Sisli Metro', 41.060300, 28.987600, 2),
('STP-013', 'Kartal Center', 40.906500, 29.189200, 3),
('STP-014', 'Maltepe Beach', 40.935800, 29.131200, 2),
('STP-015', 'Pendik Station', 40.877600, 29.233400, 3);

INSERT INTO vehicles (fleet_number, vehicle_type, capacity, in_service, commissioned) VALUES
('BUS-1001', 'bus', 85, TRUE, '2019-04-01'),
('BUS-1002', 'bus', 85, TRUE, '2019-05-15'),
('BUS-1003', 'bus', 90, TRUE, '2020-01-10'),
('BUS-1004', 'bus', 90, FALSE, '2018-11-20'),
('BUS-1005', 'bus', 95, TRUE, '2021-06-01'),
('MET-2001', 'metro_train', 1200, TRUE, '2017-03-01'),
('MET-2002', 'metro_train', 1200, TRUE, '2017-03-01'),
('MET-2003', 'metro_train', 1100, TRUE, '2018-09-12'),
('TRM-3001', 'tram', 220, TRUE, '2020-08-01'),
('TRM-3002', 'tram', 220, TRUE, '2020-08-01'),
('TRM-3003', 'tram', 200, TRUE, '2022-02-14'),
('FRY-4001', 'ferry', 450, TRUE, '2016-07-01'),
('FRY-4002', 'ferry', 380, TRUE, '2018-04-22'),
('BUS-1006', 'bus', 85, TRUE, '2022-10-05'),
('BUS-1007', 'bus', 95, TRUE, '2023-01-18');

INSERT INTO trips (route_id, vehicle_id, service_date, trip_code, headsign) VALUES
(1, 6, '2026-07-20', 'M1-20260720-01', 'Yenikapi'),
(1, 7, '2026-07-20', 'M1-20260720-02', 'Ataturk Airport'),
(2, 8, '2026-07-20', 'M2-20260720-01', 'Haciosman'),
(3, 9, '2026-07-20', 'T1-20260720-01', 'Kabatas'),
(4, 1, '2026-07-20', 'B12-20260720-01', 'Airport Terminal'),
(5, 2, '2026-07-20', 'B34-20260720-01', 'Ring CW'),
(6, 3, '2026-07-20', 'B55-20260720-01', 'Campus North'),
(7, 12, '2026-07-20', 'F1-20260720-01', 'Eminonu'),
(8, 13, '2026-07-20', 'F2-20260720-01', 'Buyukada'),
(9, 10, '2026-07-20', 'T4-20260720-01', 'Topkapi'),
(10, 5, '2026-07-20', 'B90-20260720-01', 'Night Hub'),
(1, 6, '2026-07-21', 'M1-20260721-01', 'Yenikapi'),
(2, 8, '2026-07-21', 'M2-20260721-01', 'Sisli'),
(4, 14, '2026-07-21', 'B12-20260721-01', 'Airport Terminal'),
(3, 11, '2026-07-21', 'T1-20260721-01', 'Kadikoy');

INSERT INTO trip_stop_times (trip_id, stop_id, sequence_num, arrival_time, departure_time) VALUES
(1, 1, 1, '06:00:00', '06:01:00'),
(1, 10, 2, '06:12:00', '06:13:00'),
(1, 2, 3, '06:25:00', '06:26:00'),
(1, 5, 4, '06:55:00', '06:56:00'),
(2, 5, 1, '07:00:00', '07:01:00'),
(2, 2, 2, '07:30:00', '07:31:00'),
(2, 1, 3, '07:45:00', '07:46:00'),
(3, 3, 1, '08:00:00', '08:01:00'),
(3, 11, 2, '08:10:00', '08:11:00'),
(3, 4, 3, '08:20:00', '08:21:00'),
(4, 1, 1, '09:00:00', '09:01:00'),
(4, 9, 2, '09:15:00', '09:16:00'),
(4, 3, 3, '09:30:00', '09:31:00'),
(5, 3, 1, '10:00:00', '10:02:00'),
(5, 5, 2, '10:45:00', '10:47:00'),
(6, 6, 1, '11:00:00', '11:01:00'),
(6, 11, 2, '11:20:00', '11:21:00'),
(7, 1, 1, '12:00:00', '12:05:00'),
(7, 2, 2, '12:20:00', '12:25:00'),
(8, 7, 1, '13:00:00', '13:10:00'),
(8, 1, 2, '13:40:00', '13:50:00');

INSERT INTO validators (device_serial, stop_id, status) VALUES
('VAL-10001', 1, 'online'),
('VAL-10002', 2, 'online'),
('VAL-10003', 3, 'maintenance'),
('VAL-10004', 4, 'online'),
('VAL-10005', 5, 'online'),
('VAL-10006', 6, 'online'),
('VAL-10007', 7, 'offline'),
('VAL-10008', 8, 'online'),
('VAL-10009', 9, 'online'),
('VAL-10010', 10, 'online'),
('VAL-10011', 11, 'online'),
('VAL-10012', 12, 'online'),
('VAL-10013', 13, 'online'),
('VAL-10014', 14, 'online'),
('VAL-10015', 15, 'online');

INSERT INTO devices (validator_id, vehicle_id, device_type, firmware_version, ip_address, last_seen_at) VALUES
(1, NULL, 'validator', 'v3.2.1', '10.20.1.101', NOW() - INTERVAL '5 minutes'),
(2, NULL, 'validator', 'v3.2.1', '10.20.1.102', NOW() - INTERVAL '2 minutes'),
(3, NULL, 'gate_reader', 'v2.8.0', '10.20.1.103', NOW() - INTERVAL '1 hour'),
(4, NULL, 'validator', 'v3.2.0', '10.20.2.104', NOW() - INTERVAL '10 minutes'),
(5, NULL, 'validator', 'v3.2.1', '10.20.2.105', NOW() - INTERVAL '3 minutes'),
(NULL, 1, 'onboard_unit', 'v4.0.0', '10.30.1.201', NOW() - INTERVAL '1 minute'),
(NULL, 2, 'onboard_unit', 'v4.0.0', '10.30.1.202', NOW() - INTERVAL '4 minutes'),
(NULL, 6, 'onboard_unit', 'v4.1.2', '10.30.2.206', NOW() - INTERVAL '30 seconds'),
(NULL, 7, 'onboard_unit', 'v4.1.2', '10.30.2.207', NOW() - INTERVAL '2 minutes'),
(NULL, 9, 'onboard_unit', 'v4.0.1', '10.30.3.209', NOW() - INTERVAL '6 minutes'),
(6, NULL, 'validator', 'v3.1.9', '10.20.3.106', NOW() - INTERVAL '15 minutes'),
(7, NULL, 'validator', 'v3.2.1', '10.20.3.107', NOW() - INTERVAL '8 minutes'),
(8, NULL, 'validator', 'v3.2.1', '10.20.4.108', NOW() - INTERVAL '12 minutes'),
(NULL, 12, 'onboard_unit', 'v3.9.5', '10.30.4.212', NOW() - INTERVAL '20 minutes'),
(NULL, 14, 'onboard_unit', 'v4.0.0', '10.30.5.214', NOW() - INTERVAL '7 minutes');

INSERT INTO card_transactions (card_id, fare_product_id, amount_minor, txn_type, occurred_at, stop_code, validator_serial) VALUES
(1, 1, -3500, 'tap', '2026-07-20 07:15:00+03', 'STP-001', 'VAL-10001'),
(1, 2, 12000, 'top_up', '2026-07-19 18:00:00+03', NULL, NULL),
(2, 1, -3500, 'tap', '2026-07-20 08:02:00+03', 'STP-003', 'VAL-10003'),
(3, 5, -2500, 'tap', '2026-07-20 09:10:00+03', 'STP-006', 'VAL-10006'),
(5, 1, -3500, 'tap', '2026-07-20 10:00:00+03', 'STP-002', 'VAL-10002'),
(6, 3, 45000, 'top_up', '2026-07-18 12:00:00+03', NULL, NULL),
(7, 1, -3500, 'tap', '2026-07-20 11:30:00+03', 'STP-004', 'VAL-10004'),
(9, 6, -8500, 'tap', '2026-07-20 06:45:00+03', 'STP-005', 'VAL-10005'),
(10, 1, -3500, 'tap', '2026-07-20 13:20:00+03', 'STP-007', 'VAL-10007'),
(11, 1, -3500, 'tap', '2026-07-20 14:00:00+03', 'STP-010', 'VAL-10010'),
(12, 2, 12000, 'top_up', '2026-07-17 09:00:00+03', NULL, NULL),
(14, 1, -3500, 'tap', '2026-07-20 15:10:00+03', 'STP-011', 'VAL-10011'),
(15, 7, -4000, 'tap', '2026-07-20 23:30:00+03', 'STP-003', 'VAL-10003'),
(16, 1, -3500, 'tap', '2026-07-20 16:00:00+03', 'STP-012', 'VAL-10012'),
(17, 1, -3500, 'tap', '2026-07-20 17:05:00+03', 'STP-008', 'VAL-10008'),
(18, 4, 150000, 'top_up', '2026-07-01 10:00:00+03', NULL, NULL),
(19, 1, -3500, 'tap', '2026-07-20 18:20:00+03', 'STP-009', 'VAL-10009'),
(20, 1, -3500, 'tap', '2026-07-20 19:00:00+03', 'STP-001', 'VAL-10001'),
(4, NULL, -5000, 'penalty', '2026-07-15 20:00:00+03', 'STP-003', 'VAL-10003'),
(13, NULL, -3500, 'tap', '2026-07-19 07:00:00+03', 'STP-013', 'VAL-10013');

INSERT INTO telemetry_events (device_id, event_type, payload_json, source_ip, recorded_at) VALUES
(1, 'heartbeat', '{"cpu_pct": 12, "mem_mb": 256}', '10.20.1.101', NOW() - INTERVAL '5 minutes'),
(1, 'tap_count', '{"count_hour": 142}', '10.20.1.101', NOW() - INTERVAL '1 hour'),
(2, 'heartbeat', '{"cpu_pct": 8, "mem_mb": 248}', '10.20.1.102', NOW() - INTERVAL '2 minutes'),
(3, 'error', '{"code": "READER_TIMEOUT", "severity": "warn"}', '10.20.1.103', NOW() - INTERVAL '55 minutes'),
(6, 'gps_fix', '{"lat": 41.02, "lon": 28.98}', '10.30.1.201', NOW() - INTERVAL '1 minute'),
(7, 'heartbeat', '{"cpu_pct": 15, "mem_mb": 512}', '10.30.1.202', NOW() - INTERVAL '4 minutes'),
(8, 'door_state', '{"doors_open": false}', '10.30.2.206', NOW() - INTERVAL '30 seconds'),
(9, 'speed', '{"kmh": 65}', '10.30.2.207', NOW() - INTERVAL '2 minutes'),
(10, 'heartbeat', '{"cpu_pct": 10, "mem_mb": 480}', '10.30.3.209', NOW() - INTERVAL '6 minutes'),
(11, 'firmware_ok', '{"version": "v3.1.9"}', '10.20.3.106', NOW() - INTERVAL '15 minutes'),
(12, 'offline_queue', '{"pending": 3}', '10.20.3.107', NOW() - INTERVAL '8 minutes'),
(13, 'heartbeat', '{"cpu_pct": 9, "mem_mb": 260}', '10.20.4.108', NOW() - INTERVAL '12 minutes'),
(14, 'passenger_load', '{"pct": 78}', '10.30.4.212', NOW() - INTERVAL '20 minutes'),
(15, 'heartbeat', '{"cpu_pct": 11, "mem_mb": 500}', '10.30.5.214', NOW() - INTERVAL '7 minutes'),
(1, 'network_latency', '{"ms": 45}', '203.0.113.50', NOW() - INTERVAL '3 hours');

GRANT USAGE ON SCHEMA public TO transit;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO transit;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO transit;
GRANT SELECT ON v_daily_fare_revenue, v_passenger_wallet_summary TO transit;

ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO transit;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO transit;
