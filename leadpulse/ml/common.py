"""Shared feature definitions. The API and the training scripts both use this file,
so training and serving can never disagree about how a lead becomes a feature vector."""
import numpy as np

INDUSTRIES = ["Real estate", "Finance"]
BUDGETS = ["Under ₹20L", "₹20L–50L", "₹50L–1Cr", "Above ₹1Cr"]          # ordinal 0..3
SOURCES = ["Referral", "Website form", "Property portal", "Cold campaign"]

FEATURES = (
    ["industry_finance", "budget_band"]
    + [f"source_{s}" for s in SOURCES]
    + ["days_since_contact", "email_open_rate", "pages_viewed"]
)

# Which model columns make up each factor shown to the user (one-hot columns are summed).
FACTOR_GROUPS = {
    "Industry": ["industry_finance"],
    "Budget fit": ["budget_band"],
    "Lead source": [f"source_{s}" for s in SOURCES],
    "Recent contact": ["days_since_contact"],
    "Email engagement": ["email_open_rate"],
    "Pages viewed": ["pages_viewed"],
}

def encode_row(industry, budget, source, days, open_rate, pages):
    row = [1.0 if industry == "Finance" else 0.0, float(BUDGETS.index(budget))]
    row += [1.0 if source == s else 0.0 for s in SOURCES]
    row += [float(min(days, 90)), float(open_rate), float(min(pages, 40))]
    return row

def encode_df(df):
    return np.array([encode_row(r.industry, r.budget, r.source, r.days, r.open, r.pages) for r in df.itertuples()])
