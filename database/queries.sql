--query to list pending tarnsfers older that 1 hour includind customer and recipient names
SELECT t.transfer_id, c.full_name AS customer, r.full_name AS recipient,
       t.amount, t.total, t.created_at
FROM transfers t
JOIN customers  c ON c.customer_id  = t.customer_id
JOIN recipients r ON r.recipient_id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at;

--query to show total amount and total fees per customer for this month --highest fisrst
SELECT c.customer_id, c.full_name,
       SUM(t.amount) AS total_amount,
       SUM(t.fee)    AS total_fees
FROM customers c
JOIN transfers t ON t.customer_id = c.customer_id
WHERE t.status = 'PAID'
  AND t.created_at >= date_trunc('month', now())
  AND t.created_at <  date_trunc('month', now()) + interval '1 month'
GROUP BY c.customer_id, c.full_name
ORDER BY total_amount DESC;

--for customers who have never sent a transfer
SELECT c.customer_id, c.full_name, c.email
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM transfers t WHERE t.customer_id = c.customer_id);