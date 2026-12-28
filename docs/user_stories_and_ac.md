# Market Risk Engine — User Stories & Acceptance Criteria (`MR001`)

**Scope:** Project 01 — Daily P&L ingestion, data quality controls, and SQL vs. Python reconciliation for Historical 95%/99% Value at Risk (VaR) and Expected Shortfall (ES).  
**Portfolio:** `MR001` (4 instruments, fixed-notional simulation, `seed=42`, `n=1,000` business days)  
**Loss Convention:** Positive-loss (`Loss = -PnL`)  
**Reconciliation Tolerance:** `±$0.01` on dollar metrics; `0` variance on observation and tail-day counts.

---

### US-01: Daily P&L Ingestion & Schema Contract Validation
**As a** Market Risk Business Analyst,  
**I want** daily instrument-level P&L files for `MR001` to be validated against the required schema and key constraints before loading into PostgreSQL,  
**so that** upstream feed breaks, missing columns, or duplicate rows never silently distort VaR or ES calculations.

#### Acceptance Criteria
* **AC-01.1 — Required Schema Check**
  * **Given** a daily P&L CSV export (`data/portfolio_daily_pnl.csv`) is received for ingestion
  * **When** the loader or reconciliation script reads the file header
  * **Then** the columns `business_date`, `portfolio_id`, and `daily_pnl` (plus instrument identifiers) must be present and correctly parsed; if any required column is missing, processing halts immediately with an explicit schema/contract error rather than dropping rows silently.
* **AC-01.2 — Primary Key & Null Controls**
  * **Given** records are staged into PostgreSQL
  * **When** validation rules execute against the staging table
  * **Then** composite primary key duplicates and `NULL` values in `business_date`, `portfolio_id`, or `daily_pnl` are rejected and logged for remediation.
* **AC-01.3 — Valid Portfolio Identifier Filter**
  * **Given** an incoming record contains an unmapped or invalid `portfolio_id` (e.g., `MR999`)
  * **When** portfolio reference checks run
  * **Then** the record is quarantined as an exception and excluded from `MR001` aggregation so total observation count remains intact (`n=1,000`).

---

### US-02: Positive-Loss Transformation & Tail-Day Boundary Rules
**As a** Risk Control Analyst,  
**I want** SQL and Python to apply the exact same sign convention, portfolio-day aggregation, and inclusive tail boundary (`>= VaR`),  
**so that** tail-day counts and Expected Shortfall averages are directly comparable across both engines.

#### Acceptance Criteria
* **AC-02.1 — Positive-Loss Sign Convention**
  * **Given** instrument-level `daily_pnl` rows for `MR001` exist across all 4 instruments
  * **When** rows are aggregated to the portfolio-day level (`SUM(daily_pnl)` grouped by `business_date`)
  * **Then** daily loss is calculated strictly as `Loss = -PnL`, such that trading losses appear as positive values and trading gains appear as negative values.
* **AC-02.2 — Inclusive Tail-Day Counting**
  * **Given** `n=1,000` aggregated daily loss observations for `MR001`
  * **When** Historical 95% and 99% VaR thresholds are computed
  * **Then** tail days are counted using the inclusive rule (`loss_amt >= var_threshold`), yielding exactly `50` tail days at 95% and `10` tail days at 99% in both SQL and Python.

---

### US-03: Automated SQL vs. Python VaR & ES Reconciliation
**As a** Market Risk Business Analyst,  
**I want** an automated reconciliation between PostgreSQL (`PERCENTILE_CONT`) and Python (`pandas`/`numpy` quantiles) for Historical 95%/99% VaR and ES,  
**so that** any rounding, interpolation, or logic drift is detected before EOD risk sign-off.

#### Acceptance Criteria
* **AC-03.1 — Exact Tolerance Validation**
  * **Given** `sql/03_var_es_reconciliation.sql` and `python/reconcile_risk_metrics.py` are executed on the same clean `MR001` dataset
  * **When** the reconciliation table compares `Python_Value` against `SQL_Baseline`
  * **Then**:
    * `Observations`, `Tail Days (95% >= VaR)`, and `Tail Days (99% >= VaR)` have a difference of exactly `0`.
    * `Mean Daily Loss`, `Historical 95% VaR`, `Historical 95% ES`, `Historical 99% VaR`, `Historical 99% ES`, and `Max Observed Loss` fall within `±$0.01`.
* **AC-03.2 — Exception Flagging on Breach**
  * **Given** any metric difference exceeds `±$0.01` (or any count variance is non-zero)
  * **When** the reconciliation table is generated
  * **Then** the metric is flagged for investigation (checking source file contract, aggregation granularity, sign convention, or interpolation logic) prior to sign-off.

---

### US-04: Parametric Normal VaR Benchmark Transparency
**As a** Model Risk Reviewer / Hiring Manager,  
**I want** Parametric 99% VaR (Normal) to be clearly separated from the Historical SQL baseline in reconciliation outputs,  
**so that** fat-tail model underestimation is visible without mislabeling an uncomputed SQL metric as a reconciliation break.

#### Acceptance Criteria
* **AC-04.1 — Explicit Baseline Separation**
  * **Given** `sql/03_var_es_reconciliation.sql` computes Historical VaR and ES only
  * **When** `reconcile_risk_metrics.py` outputs `Parametric 99% VaR (Normal)` (`$278,580.03`)
  * **Then** the output clearly indicates it is a Python parametric benchmark (rather than a false reconciliation break against a missing SQL baseline), unless a matching PostgreSQL normal approximation is explicitly enabled.
* **AC-04.2 — Fat-Tail Gap Documentation**
  * **Given** `MR001` contains fat-tailed shocks (Student-t, `df=5` plus stress shocks)
  * **When** Parametric 99% VaR (`$278,580.03`) is compared against Historical 99% VaR (`$452,550.51`) and Historical 99% ES (`$542,129.42`)
  * **Then** documentation explicitly explains that the gap reflects Normal-distribution tail underestimation rather than a data defect.