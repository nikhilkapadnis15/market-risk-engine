# -*- coding: utf-8 -*-
"""
Created on Thu Dec 17 19:25:58 2026

@author: Nikhil
"""

from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"   ##DEFAULT_DATA_DIR:module-level constant

def generate_market_risk_dataset(
    n_days: int = 1000,
    seed: int = 42,
    inject_defects: bool = False,
    output_dir: str | Path = DEFAULT_DATA_DIR,
    
):
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Generate 1,000 business days
    dates = pd.bdate_range(start="2022-02-01", periods=n_days)

    # 2. Instrument Master Table
    instruments = pd.DataFrame([
        {
            "instrument_id": "IRS001",
            "product_type": "IRS",
            "instrument_name": "USD 5Y Pay-Fixed Swap",
            "currency": "USD",
            "maturity_date": "2029-06-15",
            "notional": 10_000_000.0,
        },
        {
            "instrument_id": "BND001",
            "product_type": "BOND",
            "instrument_name": "UST 10Y Benchmark Note",
            "currency": "USD",
            "maturity_date": "2034-08-15",
            "notional": 8_000_000.0,
        },
        {
            "instrument_id": "EQF001",
            "product_type": "EQ_FUT",
            "instrument_name": "S&P 500 E-Mini Future",
            "currency": "USD",
            "maturity_date": "2026-03-20",
            "notional": 5_000_000.0,
        },
        {
            "instrument_id": "FXF001",
            "product_type": "FX_FWD",
            "instrument_name": "EUR/USD 3M FX Forward",
            "currency": "USD",
            "maturity_date": "2026-03-18",
            "notional": 7_000_000.0,
        },
    ])

    # 3. Portfolio Master Table
    portfolios = pd.DataFrame([
        {
            "portfolio_id": "MR001",
            "portfolio_name": "Global Multi-Asset Trading Book",
            "desk": "Cross-Asset Derivatives",
            "base_currency": "USD",
            "risk_owner": "Market Risk - Core Rates & Macro",
        }
    ])

    # 4. Correlated daily returns with fat tails (Student-t df=5) + 12 stress days
    # Order: [IRS001, BND001, EQF001, FXF001]
    annual_vols = np.array([0.065, 0.080, 0.160, 0.085])
    daily_vols = annual_vols / np.sqrt(252)
    daily_drifts = np.array([0.00010, 0.00012, 0.00030, 0.00005])

    corr_matrix = np.array([
        [1.00, -0.75, 0.15, 0.10],
        [-0.75, 1.00, -0.10, -0.05],
        [0.15, -0.10, 1.00, 0.35],
        [0.10, -0.05, 0.35, 1.00],
    ])

    chol = np.linalg.cholesky(corr_matrix)
    z_normal = rng.standard_normal(size=(n_days, 4))
    correlated_z = z_normal @ chol.T

    chi2_draws = rng.chisquare(df=5, size=(n_days, 1))
    t_scale = np.sqrt(5 / chi2_draws)
    daily_returns = daily_drifts + correlated_z * daily_vols * t_scale

    shock_indices = rng.choice(n_days, size=12, replace=False)
    daily_returns[shock_indices] += np.array([-0.012, -0.015, -0.032, -0.014])

    # 5. Build portfolio_daily_pnl rows
    rows = []
    for idx, inst in instruments.iterrows():
        inst_returns = daily_returns[:, idx]
        inst_pnl = np.round(inst["notional"] * inst_returns, 2)
        inst_mv = np.round(inst["notional"] + inst_pnl, 2)

        temp_df = pd.DataFrame({
            "business_date": dates.strftime("%Y-%m-%d"),
            "portfolio_id": "MR001",
            "instrument_id": inst["instrument_id"],
            "product_type": inst["product_type"],
            "market_value": inst_mv,
            "daily_pnl": inst_pnl,
            "daily_return": np.round(inst_returns, 6),
        })
        rows.append(temp_df)

    pnl_df = (
        pd.concat(rows, ignore_index=True)
        .sort_values(["business_date", "instrument_id"])
        .reset_index(drop=True)
    )

    if inject_defects:
        dup_row = pnl_df.iloc[[36]].copy()
        pnl_df.loc[100, "daily_pnl"] = np.nan
        pnl_df.loc[200, "portfolio_id"] = "MR999"
        pnl_df = pd.concat([pnl_df, dup_row], ignore_index=True)

    pnl_file = out_path / "portfolio_daily_pnl.csv"
    inst_file = out_path / "instrument_master.csv"
    port_file = out_path / "portfolio_master.csv"

    pnl_df.to_csv(pnl_file, index=False)
    instruments.to_csv(inst_file, index=False)
    portfolios.to_csv(port_file, index=False)

    print(f"Saved {len(pnl_df):,} rows to {pnl_file}")
    return pnl_df


if __name__ == "__main__":
    df_clean = generate_market_risk_dataset(
        n_days=1000,
        seed=42,
        inject_defects=False,
        output_dir="data",
    )

    port_pnl = df_clean.groupby("business_date")["daily_pnl"].sum()
    losses = -port_pnl
    var_99 = losses.quantile(0.99)
    es_99 = losses[losses >= var_99].mean()
    
    var_95 = losses.quantile(0.95)
    es_95 = losses[losses >= var_95].mean()
    print(f"Historical 95% 1D VaR     : USD {var_95:,.2f}")
    print(f"Historical 95% 1D ES      : USD {es_95:,.2f}")

    print(f"Portfolio Mean Daily Loss : USD {losses.mean():,.2f}")
    print(f"Historical 99% 1D VaR     : USD {var_99:,.2f}")
    print(f"Historical 99% 1D ES      : USD {es_99:,.2f}")