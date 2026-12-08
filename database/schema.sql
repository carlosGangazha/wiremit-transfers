CREATE TABLE customers (
    id          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name   TEXT        NOT NULL CHECK (length(trim(full_name)) > 0),
    email       TEXT        NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  INTEGER     NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    full_name    TEXT        NOT NULL CHECK (length(trim(full_name)) > 0),
    phone        TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_recipients_customer ON recipients(customer_id);

CREATE TABLE transfers (
    id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   INTEGER       NOT NULL REFERENCES customers(id),
    recipient_id  INTEGER       NOT NULL REFERENCES recipients(id),
    amount        NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee           NUMERIC(12,2) NOT NULL CHECK (fee >= 2),
    total         NUMERIC(12,2) NOT NULL,
    status        TEXT          NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING','PAID','FAILED','CANCELLED')),
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT total_is_amount_plus_fee CHECK (total = amount + fee)
);
CREATE INDEX idx_transfers_customer_created ON transfers(customer_id, created_at DESC);
CREATE INDEX idx_transfers_pending ON transfers(created_at) WHERE status = 'PENDING';


INSERT INTO customers (full_name, email) VALUES
  ('Tendai Moyo',    'tendai@example.com'),
  ('Rudo Chikwanha', 'rudo@example.com'),
  ('Farai Ncube',    'farai@example.com'),
  ('Nyasha Dube',    'nyasha@example.com');

INSERT INTO recipients (customer_id, full_name, phone) VALUES
  (1, 'Chipo Moyo',       '+263771000001'),
  (1, 'Tapiwa Moyo',      '+263771000002'),
  (2, 'Memory Chikwanha', '+263771000003'),
  (3, 'Blessing Ncube',   '+263771000004'),
  (3, 'Sibusiso Ncube',   '+263771000005');

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
  (1, 1,   10.00,  2.00,   12.00, 'PAID',      now() - interval '40 days'),
  (1, 1,   50.00,  2.00,   52.00, 'PAID',      now() - interval '3 days'),
  (1, 2,  100.00,  3.00,  103.00, 'PENDING',   now() - interval '3 hours'),
  (1, 2,  200.00,  6.00,  206.00, 'CANCELLED', now() - interval '2 days'),
  (2, 3,  500.00, 15.00,  515.00, 'PAID',      now() - interval '1 day'),
  (2, 3,   75.00,  2.25,   77.25, 'FAILED',    now() - interval '5 days'),
  (2, 3,  300.00,  9.00,  309.00, 'PENDING',   now() - interval '30 minutes'),
  (3, 4, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '60 days'),
  (3, 5,   20.00,  2.00,   22.00, 'PENDING',   now() - interval '2 days'),
  (3, 4,  150.00,  4.50,  154.50, 'PAID',      now() - interval '1 hour 30 minutes');
