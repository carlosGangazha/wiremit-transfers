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
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id           SERIAL PRIMARY KEY,
    customer_id  INT NOT NULL REFERENCES customers(id),
    recipient_id INT NOT NULL,
    amount       NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee          NUMERIC(12,2) NOT NULL CHECK (fee >= 0),
    total        NUMERIC(12,2) NOT NULL,
    status       TEXT NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id),
    CHECK (total = amount + fee)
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

-- fee = 3% rounded half up, minimum 2.00; total = amount + fee

INSERT INTO transfers
  (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
  (1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '40 days'),
  (1, 2,  250.00,  7.50,  257.50, 'PAID',      now() - interval '3 days'),
  (1, 1,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '3 hours'),
  (2, 3,  500.00, 15.00,  515.00, 'FAILED',    now() - interval '1 day'),
  (2, 5,   20.00,  2.00,   22.00, 'CANCELLED', now() - interval '5 days'),
  (2, 3, 1000.00, 30.00, 1030.00, 'PENDING',   now() - interval '26 hours'),
  (3, 4,   75.50,  2.27,   77.77, 'PAID',      now() - interval '2 hours'),
  (3, 4,   10.00,  2.00,   12.00, 'PENDING',   now() - interval '10 minutes'),
  (1, 2,  300.00,  9.00,  309.00, 'CANCELLED', now() - interval '2 days'),
  (3, 4,  150.25,  4.51,  154.76, 'PAID',      now() - interval '35 days');