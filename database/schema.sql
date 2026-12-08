CREATE TABLE customers (
    id         SERIAL PRIMARY KEY,
    full_name  TEXT NOT NULL,
    email      TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id          SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(id),
    full_name   TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE transfers (
    id           SERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers(id),
    recipient_id INT NOT NULL REFERENCES recipients(id),
    amount       NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee          NUMERIC(12,2) NOT NULL CHECK (fee >= 0),
    total        NUMERIC(12,2) NOT NULL,
    status       TEXT NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'CANCELLED')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_transfers_customer_created ON transfers (customer_id, created_at DESC);
CREATE INDEX idx_transfers_status_created   ON transfers (status, created_at);
CREATE INDEX idx_recipients_customer        ON recipients (customer_id);


INSERT INTO customers (full_name, email) VALUES
  ('Tendai Moyo',    'tendai@example.com'),    -- id 1
  ('Rudo Chikwanha', 'rudo@example.com'),      -- id 2
  ('Farai Ncube',    'farai@example.com'),     -- id 3
  ('Nyasha Sibanda', 'nyasha@example.com');    -- id 4, never sends a transfer

INSERT INTO recipients (customer_id, full_name) VALUES
  (1, 'Chipo Moyo'),        -- id 1
  (1, 'Tafara Moyo'),       -- id 2
  (2, 'Blessing Dube'),     -- id 3
  (3, 'Tinashe Ncube'),     -- id 4
  (2, 'Memory Chikwanha');  -- id 5

-- fee = 2% rounded half up, minimum 1.00; total = amount + fee

INSERT INTO transfers
  (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
  (1, 1,  100.00,  2.00,  102.00, 'PAID',      now() - interval '40 days'),
  (1, 2,  250.00,  5.00,  255.00, 'PAID',      now() - interval '3 days'),
  (1, 1,   50.00,  1.00,   51.00, 'PENDING',   now() - interval '3 hours'),
  (2, 3,  500.00, 10.00,  510.00, 'PAID',      now() - interval '1 day'),
  (2, 5,   20.00,  1.00,   21.00, 'CANCELLED', now() - interval '5 days'),
  (2, 3, 1000.00, 20.00, 1020.00, 'PENDING',   now() - interval '26 hours'),
  (3, 4,   75.50,  1.51,   77.01, 'PAID',      now() - interval '2 hours'),
  (3, 4,   10.00,  1.00,   11.00, 'PENDING',   now() - interval '10 minutes'),
  (1, 2,  300.00,  6.00,  306.00, 'CANCELLED', now() - interval '2 days'),
  (3, 4,  150.25,  3.01,  153.26, 'PAID',      now() - interval '35 days');