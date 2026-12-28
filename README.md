# Market Risk Engine (`MR001`)

A Market Risk Business Analyst portfolio project demonstrating **end-to-end data controls, SQL vs. Python reconciliation, and FRM Part II risk-metric validation** on a deterministic multi-instrument portfolio (`MR001`).

## Key Highlights
* **Portfolio & Simulation:** `MR001` — 4 instruments, fixed-notional simulation, deterministic `seed=42`, `n=1,000` business days (`data/portfolio_daily_pnl.csv`).
* **Loss Convention:** Positive-loss (`Loss = -PnL`) applied consistently across PostgreSQL and Python.
* **Dual-Engine Reconciliation:** PostgreSQL CTEs (`PERCENTILE_CONT`) reconciled against Python (`pandas` / `numpy` quantiles) with a strict `±$0.01` dollar tolerance and `0` variance on observation and tail-day counts.
* **Model Risk Insight:** Contrasts Parametric Normal 99% VaR against Historical 99% VaR and ES to illustrate tail underestimation under fat tails (Student-t, `df=5`).

---

## Project 01: Reconciled Baseline Results (`MR001`)

| Metric | Python Value | SQL Baseline | Diff (Py − SQL) | Status |
| :--- | ---: | ---: | ---: | :--- |
| Observations | 1,000.00 | 1,000.00 | 0.00 | Pass |
| Mean Daily Loss | $6,396.72 | $6,396.72 | $0.00 | Pass |
| Historical 95% VaR | $185,004.17 | $185,004.17 | $0.00 | Pass |
| Historical 95% ES | $308,407.18 | $308,407.18 | $0.00 | Pass |
| Tail Days (95% `>=` VaR) | 50.00 | 50.00 | 0.00 | Pass |
| Historical 99% VaR | $452,550.51 | $452,550.51 | $0.00 | Pass |
| Historical 99% ES | $542,129.42 | $542,129.43 | −$0.01 | Pass (rounding) |
| Tail Days (99% `>=` VaR) | 10.00 | 10.00 | 0.00 | Pass |
| Parametric 99% VaR (Normal) | $278,580.03 | N/A* | N/A* | Benchmark |
| Max Observed Loss | $651,208.46 | $651,208.46 | $0.00 | Pass |

*\*`sql/03_var_es_reconciliation.sql` calculates Historical VaR/ES only; Parametric 99% VaR is reported in Python as a Normal-distribution benchmark.*

---

## Repository Structure

```text
market-risk-engine/
├── data/
│   └── portfolio_daily_pnl.csv       # Deterministic seed=42 daily P&L dataset (MR001)
├── sql/
│   └── 03_var_es_reconciliation.sql  # CTE-based PostgreSQL VaR/ES reconciliation
├── python/
│   ├── generate_risk_data.py         # Synthetic multi-instrument P&L generator
│   └── reconcile_risk_metrics.py     # Python quantile, ES & SQL baseline check
├── docs/
│   ├── market_risk_ba_spec.md        # Functional spec, lineage & DQ control rules
│   └── user_stories_and_ac.md        # Testable BA user stories (Given/When/Then)
└── README.md