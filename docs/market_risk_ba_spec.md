# Market Risk BA Functional Specification (FRD) — Portfolio MR001

**Document Status:** Draft v1.0 (Portfolio Baseline)  
**Scope:** Multi-Asset Market Risk Engine (`nikhilkapadnis15/market-risk-engine`)  
**Primary Portfolio:** `MR001` (Global Multi-Asset Trading Book)

---

## 1. Business Requirements Context (BRD Summary)

### 1.1 Business Problem
End-of-day (EOD) market risk reporting requires a verifiable, auditable chain from instrument-level P&L feeds through relational storage (`PostgreSQL`) to quantitative risk analytics (`Python`). Normal/parametric approximations understate tail severity when portfolios exhibit fat tails, correlation shifts, or discrete stress shocks.

### 1.2 Objectives
* Establish a single reconciled baseline for **Historical VaR** and **Historical Expected Shortfall (ES)** at the **95%** and **99%** confidence levels for portfolio `MR001`.
* Enforce deterministic data provenance (`seed=42`, `1,000` business days from `2022-02-01` to `2025-12-01`, `4,000` rows) so runs are reproducible across environments.
* Codify ingestion gates, schema sizing rules, and reconciliation tolerances suitable for Model Risk Management (MRM) and Risk BA sign-off.

### 1.3 In-Scope Instruments & Reference Coverage
| Instrument ID | Product Type | Instrument Name | Currency | Maturity | Notional (USD) | Funding / Exposure Basis |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| `IRS001` | `IRS` | USD 5Y Pay-Fixed Swap | USD | 2029-06-15 | 10,000,000.00 | Unfunded derivative (fixed-notional sim) |
| `BND001` | `BOND` | UST 10Y Benchmark Note | USD | 2034-08-15 | 8,000,000.00 | Funded cash instrument |
| `EQF001` | `EQ_FUT` | S&P 500 E-Mini Future | USD | 2026-03-20 | 5,000,000.00 | Exchange-traded derivative (margin/notional) |
| `FXF001` | `FX_FWD` | EUR/USD 3M FX Forward | USD | 2026-03-18 | 7,000,000.00 | Unfunded derivative (fixed-notional sim) |

---

## 2. Sign, Return & Simulation Conventions

### 2.1 Positive-Loss Convention
All risk metrics are reported on a **positive-loss** basis so higher numbers always indicate greater severity:

$$\text{Portfolio P\&L}_t = \sum_{i} \text{daily\_pnl}_{t,i}, \qquad \text{Loss}_t = -\text{Portfolio P\&L}_t$$

* A negative `daily_pnl` (loss day) produces a positive `Loss_t`.
* A positive `daily_pnl` (gain day) produces a negative `Loss_t`.

### 2.2 Funded vs. Unfunded Return Handling
* **Funded assets (`BOND`):** Market-value-based return framing applies in production feeds.
* **Unfunded / margin-based derivatives (`IRS`, `FX_FWD`, `EQ_FUT`):** Notional-normalized returns or raw dollar P&L are used rather than cash market-value ratios.
* **Simulation convention:** `python/generate_risk_data.py` uses fixed-notional scaling (`daily_pnl = round(notional * r, 2)` and `market_value = round(notional + daily_pnl, 2)`), correlated via Cholesky decomposition with Student-$t$ ($\text{df}=5$) fat tails and 12 discrete stress shocks.

---

## 3. Data Ingestion & Schema Controls

### 3.1 Schema & Key Constraints
* `portfolio_master`: PK `portfolio_id`; descriptive fields widened to `VARCHAR(100)` (`portfolio_name`, `desk`, `risk_owner`) to prevent truncation defects.
* `instrument_master`: PK `instrument_id`; `instrument_name` sized to `VARCHAR(100)`; `notional` stored as `NUMERIC(18, 2)`.
* `portfolio_daily_pnl`: Composite PK `(business_date, portfolio_id, instrument_id)`; `market_value` and `daily_pnl` as `NUMERIC(18, 2)`, `daily_return` as `NUMERIC(12, 6)`.

### 3.2 Mandatory Ingestion & DQ Gates (`sql/02_ingestion_dq_checks.sql`)
1. **Completeness & Row Count:** Verify exact trading-day coverage (`1,000` distinct `business_date` values and `4,000` rows for `MR001` on clean loads).
2. **Primary Key Uniqueness:** Reject duplicate `(business_date, portfolio_id, instrument_id)` records (verified via `inject_defects=True` duplicate-row test).
3. **Null Gate:** Fail or quarantine batches where `daily_pnl`, `market_value`, or `daily_return` is `NULL`.
4. **Referential Integrity:** Reject unknown `portfolio_id` (e.g., `MR999` defect test) or unmapped `instrument_id` values prior to downstream aggregation.
5. **Date Continuity:** Flag gaps outside expected business-day calendars.

---

## 4. Risk Metric Formulas & Reconciliation Tolerances

### 4.1 Formula Definitions
* **Historical VaR ($\alpha \in \{0.95, 0.99\}$):** Continuous linear-interpolated quantile of `Loss_t` — `PERCENTILE_CONT(alpha) WITHIN GROUP (ORDER BY loss_amt)` in PostgreSQL and `losses.quantile(alpha)` in `pandas`.
* **Historical Expected Shortfall (ES):** Conditional mean of losses meeting or exceeding the VaR cutoff (`loss_amt >= var_alpha`), computed via `AVG(loss_amt) FILTER (WHERE loss_amt >= threshold)` in SQL and `losses[losses >= var_alpha].mean()` in Python.
* **Tail-Day Rule:** Document inclusive (`>=`) vs. strict (`>`) explicitly. On discrete/tied quantiles, tie-handling can alter tail counts; for `MR001` (`n = 1,000`), `tail_days_95 = 50` and `tail_days_99 = 10`.

### 4.2 Baseline Reconciliation Results (`MR001`, `n = 1,000`)
| Metric | SQL (`03_var_es_reconciliation.sql`) | Python (`reconcile_risk_metrics.py`) | Variance (SQL − Py) | Status |
| :--- | ---: | ---: | ---: | :--- |
| Mean Daily Loss | $6,396.72 | $6,396.72 | $0.00 | Pass |
| Historical 95% VaR | $185,004.17 | $185,004.17 | $0.00 | Pass |
| Historical 95% ES | $308,407.18 | $308,407.18 | $0.00 | Pass |
| Historical 99% VaR | $452,550.51 | $452,550.51 | $0.00 | Pass |
| Historical 99% ES | $542,129.43 | $542,129.42 | +$0.01 | Pass (within tol.) |
| Max Observed Loss | $651,208.46 | $651,208.46 | $0.00 | Pass |

### 4.3 Tolerance & Escalation Thresholds
* **Exact / Single-Pass Metrics (Counts, Dates, Quantiles, Max Loss):** `0` variance tolerance (exact match required).
* **Multi-Step Floating-Point Averages (ES, Mean Loss):** Advisory warning above `±$0.01` (intermediate rounding); hard break / sign-off block above `±$0.05` or any `tail_days` count mismatch.
* **Break Protocol:** Freeze downstream risk reporting, log root cause (rounding, tie rule, stale feed, or schema drift), re-run `02_ingestion_dq_checks.sql`, and re-verify before sign-off.`