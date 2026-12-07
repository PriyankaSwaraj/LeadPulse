"""Simulated leads in the LeadPulse schema.

WHY SIMULATED: real conversion records for finance/real-estate sales teams are commercially
sensitive and not public. This generator produces leads whose conversion odds follow a
documented, noisy rule (below). A model trained on it learns THIS rule, so its accuracy says
how well the pipeline recovers a relationship, not how well it predicts real customers.
To train on real data, export your CRM history with the same columns and run:
    python ml/train.py --data my_leads.csv
Columns: industry, budget, source, days, open, pages, converted (0/1).
"""
import numpy as np, pandas as pd
from common import BUDGETS, SOURCES

def simulate(n=24000, seed=7):
    rng = np.random.default_rng(seed)
    fin = rng.random(n) < 0.5
    band = rng.choice(4, size=n, p=[0.30, 0.30, 0.25, 0.15])
    src = np.empty(n, dtype=int)
    p_re = [0.15, 0.30, 0.35, 0.20]; p_fin = [0.20, 0.35, 0.10, 0.35]
    for i in range(n):
        src[i] = rng.choice(4, p=p_fin if fin[i] else p_re)
    days = np.clip(np.exp(rng.normal(2.3, 0.9, n)), 0, 90).round().astype(int)
    open_rate = np.clip(rng.beta(2, 3, n), 0, 1).round(2)
    pages = np.clip(rng.poisson(3 + 6 * open_rate), 0, 40)

    budget_w = np.where(fin[:, None], [[-0.8, -0.1, 0.5, 0.9]], [[-1.0, -0.2, 0.6, 1.1]])[np.arange(n), band]
    source_w = np.array([[0.9, 0.3, -0.1, -0.8], [0.9, 0.3, -0.4, -0.8]])[fin.astype(int), src]
    day_w = np.where(fin, -0.055, -0.03)                       # finance leads cool faster
    z = (-2.45 + budget_w + source_w + day_w * days + 2.6 * open_rate + 0.13 * pages
         + 0.9 * open_rate * (band >= 2))                        # engagement matters more at higher budgets
    z += rng.normal(0, 0.8, n)                                   # unexplained variation
    y = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    flip = rng.random(n) < 0.03                                  # 3% label noise
    y = np.where(flip, 1 - y, y)
    return pd.DataFrame({
        "industry": np.where(fin, "Finance", "Real estate"),
        "budget": [BUDGETS[b] for b in band], "source": [SOURCES[s] for s in src],
        "days": days, "open": open_rate, "pages": pages, "converted": y,
    })

if __name__ == "__main__":
    d = simulate(); print(d.shape, "conversion rate", round(d.converted.mean(), 3)); print(d.head(3))
