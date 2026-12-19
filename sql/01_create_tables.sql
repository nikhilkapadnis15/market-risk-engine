-- 1. Create reference and daily P&L tables for risk_engine_db
CREATE TABLE IF NOT EXISTS portfolio_master (
    portfolio_id   VARCHAR(20)  PRIMARY KEY,
    portfolio_name VARCHAR(100) NOT NULL,
    desk           VARCHAR(100),
    base_currency  VARCHAR(3),
    risk_owner     VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS instrument_master (
    instrument_id   VARCHAR(20)    PRIMARY KEY,
    product_type    VARCHAR(20)    NOT NULL,
    instrument_name VARCHAR(100),
    currency        VARCHAR(3),
    maturity_date   DATE,
    notional        NUMERIC(18, 2)
);

CREATE TABLE IF NOT EXISTS portfolio_daily_pnl (
    business_date DATE           NOT NULL,
    portfolio_id  VARCHAR(20)    NOT NULL,
    instrument_id VARCHAR(20)    NOT NULL,
    product_type  VARCHAR(20)    NOT NULL,
    market_value  NUMERIC(18, 2),
    daily_pnl     NUMERIC(18, 2),
    daily_return  NUMERIC(12, 6),
    PRIMARY KEY (business_date, portfolio_id, instrument_id)
);