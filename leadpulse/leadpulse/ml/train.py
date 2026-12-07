"""Train the LeadPulse scoring model (XGBoost) and write model/ artifacts.

    python ml/train.py                      # trains on simulated leads (see simulate.py)
    python ml/train.py --data my_leads.csv  # trains on real CRM history, same columns
"""
import argparse, json, sys, datetime, pathlib
import numpy as np, pandas as pd, xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common import FEATURES, encode_df
from simulate import simulate

ROOT = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--data"); args = ap.parse_args()

real = bool(args.data)
df = pd.read_csv(args.data) if real else simulate()
X = pd.DataFrame(encode_df(df), columns=FEATURES); y = df["converted"].to_numpy()
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.15, stratify=y, random_state=7)
X_tr, X_va, y_tr, y_va = train_test_split(X_tr, y_tr, test_size=0.1765, stratify=y_tr, random_state=7)  # ~70/15/15

clf = xgb.XGBClassifier(n_estimators=600, learning_rate=0.05, max_depth=4, subsample=0.8, colsample_bytree=0.9,
                        min_child_weight=5, eval_metric="logloss", early_stopping_rounds=30, random_state=7)
clf.fit(X_tr, y_tr, eval_set=[(X_va, y_va)], verbose=False)
p = clf.predict_proba(X_te)[:, 1]; score = np.rint(p * 100)

def prec_rec(mask):
    tp = int(((mask) & (y_te == 1)).sum()); n = int(mask.sum())
    return (tp / n if n else None), tp / int((y_te == 1).sum())
hot_p, hot_r = prec_rec(score >= 70); _, wh_r = prec_rec(score >= 40)
tiers = {}
for name, m in [("hot", score >= 70), ("warm", (score >= 40) & (score < 70)), ("cold", score < 40)]:
    tiers[name] = {"leads": int(m.sum()), "actual_conversion_rate": round(float(y_te[m].mean()), 3) if m.sum() else None}

lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X_tr, y_tr)
rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=7, n_jobs=-1).fit(X_tr, y_tr)
metrics = {
    "model_version": "v1.0", "algorithm": "XGBoost (gradient-boosted trees)", "explanations": "TreeSHAP via XGBoost pred_contribs",
    "trained_on": "real CRM history (user supplied)" if real else "SIMULATED leads (ml/simulate.py), not real customers",
    "trained_at": datetime.date.today().isoformat(), "xgboost_version": xgb.__version__,
    "rows": {"total": int(len(df)), "train": int(len(X_tr)), "validation": int(len(X_va)), "test": int(len(X_te))},
    "conversion_rate": round(float(y.mean()), 3), "best_iteration": int(clf.best_iteration),
    "test": {
        "roc_auc": round(roc_auc_score(y_te, p), 4), "pr_auc": round(average_precision_score(y_te, p), 4),
        "brier": round(brier_score_loss(y_te, p), 4),
        "hot_precision_score_ge_70": None if hot_p is None else round(hot_p, 3), "hot_recall": round(hot_r, 3),
        "recall_warm_and_hot_score_ge_40": round(wh_r, 3), "tiers": tiers,
    },
    "baselines_test_roc_auc": {
        "logistic_regression": round(roc_auc_score(y_te, lr.predict_proba(X_te)[:, 1]), 4),
        "random_forest": round(roc_auc_score(y_te, rf.predict_proba(X_te)[:, 1]), 4),
        "xgboost": round(roc_auc_score(y_te, p), 4),
    },
}
(ROOT / "model").mkdir(exist_ok=True)
clf.get_booster().save_model(str(ROOT / "model" / "leadpulse_xgb.json"))
(ROOT / "model" / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(metrics, indent=2, ensure_ascii=False))
