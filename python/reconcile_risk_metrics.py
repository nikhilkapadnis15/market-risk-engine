# -*- coding: utf-8 -*-
"""
Created on Fri Dec 18 18:22:34 2026

@author: Nikhil
"""

import pandas as pd
from scipy.stats import norm

df = pd.read_csv(r"F:\WORK\Risk\market-risk-engine\data\portfolio_daily_pnl.csv")
df["business_date"] = pd.to_datetime(df["business_date"])

# Filter to MR001 and aggregate to daily portfolio P&L
port_pnl = (
    df[df["portfolio_id"] == "MR001"]
    .groupby("business_date")["daily_pnl"]
    .sum()
    .sort_index()
)

# Positive loss convention: Loss = -PnL
losses = -port_pnl

py_obs = len(losses)
py_mean_loss = losses.mean()
py_var_95 = losses.quantile(0.95)
py_var_99 = losses.quantile(0.99)

# Bonus: Parametric (Normal) 99% VaR and Historical 99% ES
mu = losses.mean()
sigma = losses.std(ddof=1)
z_99 = norm.ppf(0.99)
param_var_99 = mu + z_99 * sigma
hist_es_99 = losses[losses >= py_var_99].mean()

recon = pd.DataFrame({
    "Metric": ["Observations", "Mean Daily Loss", "Historical 95% VaR", "Historical 99% VaR"],
    "Python": [py_obs, round(py_mean_loss, 2), round(py_var_95, 2), round(py_var_99, 2)],
})

print(recon.to_string(index=False))
print(f"\nHistorical 99% ES : {hist_es_99:,.2f}")
print(f"Parametric 99% VaR : {param_var_99:,.2f}")