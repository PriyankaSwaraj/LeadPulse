"""Real-data check: run the same pipeline (XGBoost vs baselines, TreeSHAP) on the UCI Bank Marketing
data (Moro, Rita & Cortez, 2014; CC BY 4.0). Target: did the client subscribe a term deposit.
`duration` (call length) is excluded because it is only known after the call ends (target leakage).

    python ml/benchmark_uci.py                 # downloads bank-full.csv from a GitHub mirror
    python ml/benchmark_uci.py --csv bank-full.csv
"""
import argparse, io, json, pathlib, urllib.request
import numpy as np, pandas as pd, xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, precision_recall_curve
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

URL = "https://raw.githubusercontent.com/avidunixuser/banking/master/data/bank_full_raw.csv"
ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--csv"); a = ap.parse_args()
raw = open(a.csv, "rb").read() if a.csv else urllib.request.urlopen(URL, timeout=60).read()
df = pd.read_csv(io.BytesIO(raw), sep=";"); df.columns = [c.strip('"') for c in df.columns]
for c in df.select_dtypes(exclude="number").columns: df[c] = df[c].astype(str).str.strip('"')
y = (df["y"] == "yes").astype(int).to_numpy()
X = pd.get_dummies(df.drop(columns=["y", "duration"]), dtype=float)

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=7)
X_tr, X_va, y_tr, y_va = train_test_split(X_tr, y_tr, test_size=0.125, stratify=y_tr, random_state=7)
clf = xgb.XGBClassifier(n_estimators=800, learning_rate=0.03, max_depth=4, subsample=0.8, colsample_bytree=0.8,
                        min_child_weight=3, eval_metric="logloss", early_stopping_rounds=40, random_state=7)
clf.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
p = clf.predict_proba(X_te)[:, 1]; pv = clf.predict_proba(X_va)[:, 1]
pr, rc, th = precision_recall_curve(y_va, pv); f1 = 2 * pr * rc / (pr + rc + 1e-9); t = float(th[np.argmax(f1[:-1])])
pred = p >= t; tp = int((pred & (y_te == 1)).sum())
top = np.argsort(-p)[: len(p) // 10]
lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(X_tr, y_tr)
rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=7, n_jobs=-1).fit(X_tr, y_tr)
out = {
    "dataset": "UCI Bank Marketing, bank-full (real)", "rows": int(len(df)), "features_used": int(X.shape[1]),
    "excluded": ["duration (leakage)"], "positive_rate": round(float(y.mean()), 4),
    "split": "stratified 70/10/20 train/validation/test",
    "test": {
        "roc_auc": round(roc_auc_score(y_te, p), 4), "pr_auc": round(average_precision_score(y_te, p), 4),
        "threshold_from_validation_f1": round(t, 3),
        "precision_at_threshold": round(tp / max(int(pred.sum()), 1), 3), "recall_at_threshold": round(tp / int((y_te == 1).sum()), 3),
        "top_decile_conversion_rate": round(float(y_te[top].mean()), 3),
        "top_decile_lift_vs_average": round(float(y_te[top].mean() / y_te.mean()), 2),
    },
    "baselines_test_roc_auc": {"logistic_regression": round(roc_auc_score(y_te, lr.predict_proba(X_te)[:, 1]), 4),
                               "random_forest": round(roc_auc_score(y_te, rf.predict_proba(X_te)[:, 1]), 4),
                               "xgboost": round(roc_auc_score(y_te, p), 4)},
}
(ROOT / "model" / "benchmark_uci.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
