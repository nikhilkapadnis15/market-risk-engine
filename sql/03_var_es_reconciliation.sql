-- 3. Portfolio daily loss series, Historical VaR, and Historical ES (95% & 99%)
-- Positive-loss convention: Loss = -PnL
WITH daily_port_pnl AS (
    SELECT
        business_date,
        portfolio_id,
        SUM(daily_pnl) AS portfolio_pnl
    FROM portfolio_daily_pnl
    WHERE portfolio_id = 'MR001'
    GROUP BY business_date, portfolio_id
),
daily_losses AS (
    SELECT
        business_date,
        portfolio_id,
        -portfolio_pnl AS loss_amt
    FROM daily_port_pnl
),
thresholds AS (
    SELECT
        portfolio_id,
        PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY loss_amt) AS var_95,
        PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY loss_amt) AS var_99
    FROM daily_losses
    GROUP BY portfolio_id
)
SELECT
    l.portfolio_id,
    COUNT(*)                                                                  AS obs_count,
    ROUND(AVG(l.loss_amt)::numeric, 2)                                        AS mean_loss_sql,
    ROUND(t.var_95::numeric, 2)                                               AS hist_var_95_sql,
    ROUND(AVG(l.loss_amt) FILTER (WHERE l.loss_amt >= t.var_95)::numeric, 2)  AS hist_es_95_sql,
    COUNT(*) FILTER (WHERE l.loss_amt >= t.var_95)                            AS tail_days_95,
    ROUND(t.var_99::numeric, 2)                                               AS hist_var_99_sql,
    ROUND(AVG(l.loss_amt) FILTER (WHERE l.loss_amt >= t.var_99)::numeric, 2)  AS hist_es_99_sql,
    COUNT(*) FILTER (WHERE l.loss_amt >= t.var_99)                            AS tail_days_99,
    ROUND(MAX(l.loss_amt)::numeric, 2)                                        AS max_loss_sql
FROM daily_losses l
JOIN thresholds t
    ON l.portfolio_id = t.portfolio_id
GROUP BY l.portfolio_id, t.var_95, t.var_99;