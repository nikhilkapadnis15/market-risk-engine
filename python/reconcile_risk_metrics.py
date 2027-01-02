from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "portfolio_daily_pnl.csv"

# Optional SQL baseline reference for MR001 (from 03_var_es_reconciliation.sql)
SQL_BASELINE_MR001 = {
    "Observations": 1000,
    "Mean Daily Loss": 6396.72,
    "Historical 95% VaR": 185004.17,
    "Historical 95% ES": 308407.18,
    "Tail Days (95% >= VaR)": 50,
    "Historical 99% VaR": 452550.51,
    "Historical 99% ES": 542129.43,
    "Tail Days (99% >= VaR)": 10,
    "Max Observed Loss": 651208.46,
}


def main(portfolio_id: str = "MR001") -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing P&L file at: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    df["business_date"] = pd.to_datetime(df["business_date"])

    port_pnl = (
        df[df["portfolio_id"] == portfolio_id]
        .groupby("business_date")["daily_pnl"]
        .sum()
        .sort_index()
    )

    # Positive-loss convention: Loss = -PnL
    losses = -port_pnl

    var_95 = float(losses.quantile(0.95))
    var_99 = float(losses.quantile(0.99))

    tail_95 = losses[losses >= var_95]
    tail_99 = losses[losses >= var_99]

    es_95 = float(tail_95.mean())
    es_99 = float(tail_99.mean())

    mu = float(losses.mean())
    sigma = float(losses.std(ddof=1))
    param_var_99 = mu + norm.ppf(0.99) * sigma

    rows = [
        ("Observations", len(losses), SQL_BASELINE_MR001.get("Observations")),
        ("Mean Daily Loss", round(mu, 2), SQL_BASELINE_MR001.get("Mean Daily Loss")),
        ("Historical 95% VaR", round(var_95, 2), SQL_BASELINE_MR001.get("Historical 95% VaR")),
        ("Historical 95% ES", round(es_95, 2), SQL_BASELINE_MR001.get("Historical 95% ES")),
        ("Tail Days (95% >= VaR)", int(len(tail_95)), SQL_BASELINE_MR001.get("Tail Days (95% >= VaR)")),
        ("Historical 99% VaR", round(var_99, 2), SQL_BASELINE_MR001.get("Historical 99% VaR")),
        ("Historical 99% ES", round(es_99, 2), SQL_BASELINE_MR001.get("Historical 99% ES")),
        ("Tail Days (99% >= VaR)", int(len(tail_99)), SQL_BASELINE_MR001.get("Tail Days (99% >= VaR)")),
        ("Parametric 99% VaR (Normal)", round(param_var_99, 2), None),
        ("Max Observed Loss", round(float(losses.max()), 2), SQL_BASELINE_MR001.get("Max Observed Loss")),
    ]

    summary = pd.DataFrame(rows, columns=["Metric", "Python_Value", "SQL_Baseline"])
    summary["Diff_Py_Minus_SQL"] = np.where(
        summary["SQL_Baseline"].notna(),
        (summary["Python_Value"] - summary["SQL_Baseline"]).round(2),
        np.nan,
    )

    print(f"Portfolio: {portfolio_id} | Source: {DATA_PATH}")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
    

    