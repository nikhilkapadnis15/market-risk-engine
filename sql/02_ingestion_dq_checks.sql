-- 2. Post-load data quality & completeness checks
SELECT
    portfolio_id,
    COUNT(*)                                           AS total_rows,
    COUNT(DISTINCT business_date)                      AS trading_days,
    MIN(business_date)                                 AS min_date,
    MAX(business_date)                                 AS max_date,
    COUNT(*) FILTER (WHERE daily_pnl IS NULL)          AS null_pnl_rows,
    COUNT(*) FILTER (WHERE market_value IS NULL)       AS null_mv_rows,
    COUNT(*) FILTER (WHERE daily_return IS NULL)       AS null_return_rows
FROM portfolio_daily_pnl
GROUP BY portfolio_id
ORDER BY portfolio_id;