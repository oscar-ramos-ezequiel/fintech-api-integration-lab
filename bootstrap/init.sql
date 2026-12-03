-- Synthetic data for a new local lab only.
CREATE TABLE invoices (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer VARCHAR(255) NOT NULL,
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'EUR',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO invoices (customer, amount, currency, status) VALUES
    ('Demo Bank', 1250.00, 'EUR', 'paid'),
    ('Demo Financial Services', 850.00, 'EUR', 'pending'),
    ('Demo European Bank', 2500.00, 'EUR', 'pending');
