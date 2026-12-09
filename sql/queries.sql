-- ============================================================================
-- PesaPap Mobile Money Capstone (Track B) — Analytical SQL Queries
-- Database: pesapap_capstone.db (pseudonymised user_hash; no raw PII)
-- ============================================================================

-- QUERY 1: Acquisition Channel Performance & Revenue (INNER JOIN + GROUP BY)
-- Question: Which acquisition channels bring the most active users, completed
-- transactions, and KES volume?
SELECT
    u.acquisition_channel,
    COUNT(DISTINCT u.user_hash) AS active_users,
    COUNT(t.txn_id) AS completed_txns,
    ROUND(SUM(t.amount_kes), 2) AS total_volume_kes,
    ROUND(AVG(t.amount_kes), 2) AS avg_txn_kes,
    ROUND(SUM(t.amount_kes) * 1.0 / COUNT(DISTINCT u.user_hash), 2) AS volume_per_active_user_kes
FROM users AS u
INNER JOIN transactions AS t
    ON u.user_hash = t.user_hash
WHERE t.status = 'Completed'
GROUP BY u.acquisition_channel
ORDER BY total_volume_kes DESC;


-- QUERY 2: High-Value Repeat Users (JOIN + GROUP BY ... HAVING)
-- Question: Which users are high-value repeat transactors (at least 5 completed
-- transactions and at least 15,000 KES total completed volume)?
SELECT
    u.user_hash,
    u.county,
    u.acquisition_channel,
    u.kyc_tier,
    COUNT(t.txn_id) AS completed_txn_count,
    ROUND(SUM(t.amount_kes), 2) AS total_spend_kes
FROM users AS u
INNER JOIN transactions AS t
    ON u.user_hash = t.user_hash
WHERE t.status = 'Completed'
GROUP BY
    u.user_hash,
    u.county,
    u.acquisition_channel,
    u.kyc_tier
HAVING COUNT(t.txn_id) >= 5
   AND SUM(t.amount_kes) >= 15000.0
ORDER BY total_spend_kes DESC;


-- QUERY 3: Product Mix & Completion Rate by Payment Product
-- Question: How do transaction counts, completion rates, and completed KES
-- volumes compare across mobile-money products?
SELECT
    product,
    COUNT(*) AS total_attempts,
    SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_txns,
    ROUND(
        100.0 * SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS completion_rate_pct,
    ROUND(
        SUM(CASE WHEN status = 'Completed' THEN amount_kes ELSE 0.0 END),
        2
    ) AS completed_volume_kes
FROM transactions
GROUP BY product
ORDER BY completed_volume_kes DESC;


-- QUERY 4: County & KYC Tier Breakdown (LEFT JOIN + Aggregation)
-- Question: How does completed transaction volume distribute across Kenyan
-- counties and KYC tiers?
SELECT
    u.county,
    u.kyc_tier,
    COUNT(DISTINCT u.user_hash) AS registered_users,
    COUNT(DISTINCT t.user_hash) AS transacting_users,
    ROUND(COALESCE(SUM(CASE WHEN t.status = 'Completed' THEN t.amount_kes END), 0.0), 2) AS completed_volume_kes
FROM users AS u
LEFT JOIN transactions AS t
    ON u.user_hash = t.user_hash
GROUP BY
    u.county,
    u.kyc_tier
ORDER BY completed_volume_kes DESC;


-- QUERY 5: Monthly Volume Trend, MoM Growth & Cumulative Volume (Window Functions)
-- Question: How does completed monthly transaction volume evolve over time, and
-- what is the month-over-month change and cumulative running total?
WITH monthly_metrics AS (
    SELECT
        strftime('%Y-%m', txn_date) AS txn_month,
        COUNT(DISTINCT user_hash) AS mau,
        COUNT(*) AS completed_txns,
        ROUND(SUM(amount_kes), 2) AS monthly_volume_kes
    FROM transactions
    WHERE status = 'Completed'
    GROUP BY strftime('%Y-%m', txn_date)
)
SELECT
    txn_month,
    mau,
    completed_txns,
    monthly_volume_kes,
    LAG(monthly_volume_kes) OVER (ORDER BY txn_month) AS prev_month_volume_kes,
    ROUND(
        monthly_volume_kes - LAG(monthly_volume_kes) OVER (ORDER BY txn_month),
        2
    ) AS mom_diff_kes,
    ROUND(
        100.0 * (monthly_volume_kes - LAG(monthly_volume_kes) OVER (ORDER BY txn_month))
        / NULLIF(LAG(monthly_volume_kes) OVER (ORDER BY txn_month), 0),
        2
    ) AS mom_growth_pct,
    ROUND(
        SUM(monthly_volume_kes) OVER (ORDER BY txn_month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
        2
    ) AS cumulative_volume_kes
FROM monthly_metrics
ORDER BY txn_month;


-- QUERY 6: Cohort Retention Matrix by Signup Month & Month Index (CTE + Window)
-- Question: What percentage of each monthly signup cohort remains active in
-- subsequent calendar months after signup?
WITH user_cohorts AS (
    SELECT
        user_hash,
        strftime('%Y-%m', signup_date) AS cohort_month
    FROM users
),
user_activity_months AS (
    SELECT DISTINCT
        t.user_hash,
        uc.cohort_month,
        strftime('%Y-%m', t.txn_date) AS active_month,
        (
            (CAST(strftime('%Y', t.txn_date) AS INTEGER) - CAST(strftime('%Y', uc.cohort_month || '-01') AS INTEGER)) * 12
            + (CAST(strftime('%m', t.txn_date) AS INTEGER) - CAST(strftime('%m', uc.cohort_month || '-01') AS INTEGER))
        ) AS months_since_signup
    FROM transactions AS t
    INNER JOIN user_cohorts AS uc
        ON t.user_hash = uc.user_hash
    WHERE t.status = 'Completed'
      AND strftime('%Y-%m', t.txn_date) >= uc.cohort_month
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_users
    FROM user_cohorts
    GROUP BY cohort_month
)
SELECT
    uam.cohort_month,
    cs.cohort_users,
    uam.months_since_signup,
    COUNT(DISTINCT uam.user_hash) AS active_users,
    ROUND(100.0 * COUNT(DISTINCT uam.user_hash) / cs.cohort_users, 2) AS retention_rate_pct
FROM user_activity_months AS uam
INNER JOIN cohort_sizes AS cs
    ON uam.cohort_month = cs.cohort_month
WHERE uam.months_since_signup >= 0
GROUP BY
    uam.cohort_month,
    cs.cohort_users,
    uam.months_since_signup
ORDER BY
    uam.cohort_month,
    uam.months_since_signup;