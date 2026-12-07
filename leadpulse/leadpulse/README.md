# LeadPulse AI: model, API and web interface, connected

Browser (React)  ->  FastAPI scoring service  ->  trained XGBoost model (TreeSHAP explanations)

## Run it (Windows, Mac or Linux; needs Python 3.9+)

    Windows:   double-click run.bat
    Mac/Linux: ./run.sh
    Manual:    pip install -r requirements.txt
               python -m uvicorn api.app:app --port 8000
               then open http://127.0.0.1:8000

The page and the model are served by the same process. Do NOT open api/static/index.html by
double-click: it needs the API. If the server is down the page says so; it never shows made-up scores.
API docs (try requests in the browser): http://127.0.0.1:8000/docs

## What is connected
- `POST /api/leads/score`, `POST /api/leads/score-batch`: score, tier (Hot 70+, Warm 40-69, Cold below 40) and the factors that moved the score.
- Factors are **TreeSHAP values** from the model (XGBoost `pred_contribs`). They add up exactly to the model output (tested).
- `GET /api/model`: model card with data used, test metrics and the real-data benchmark.

## What the model was trained on (read this before presenting)
**The model in the app is trained on SIMULATED leads** (`ml/simulate.py`, a documented noisy rule), because real
finance / real-estate conversion records are not public. It therefore learns that rule; its numbers show the pipeline
works, **not** how it would perform on real customers. To use real data, export CRM history with columns
`industry,budget,source,days,open,pages,converted` and run `python ml/train.py --data my_leads.csv`.

### Results on the simulated data (held-out test, 3600 leads)
| Metric | Value |
|---|---|
| ROC-AUC | 0.77 |
| Hot tier precision (score >= 70) | 0.796 (target 0.75: met) |
| Recall of Hot + Warm (score >= 40) | 0.578 (target 0.65: **not met**) |
| Actual conversion rate by tier | Hot 0.796, Warm 0.537, Cold 0.193 |
| ROC-AUC: Logistic Regression / Random Forest / XGBoost | 0.7699 / 0.754 / 0.77 |

On simulated data the three models tie, because the simulated rule is almost linear. That is expected and is not evidence for or against XGBoost.

### Real-data check: UCI Bank Marketing (45,211 real contacts, `python ml/benchmark_uci.py`)
Same pipeline, real term-deposit outcomes, call duration excluded (leakage). Held-out test:
ROC-AUC **0.8059**; top-decile lift **4.39x** (top 10% of clients convert at 0.513 vs 0.117 overall).
ROC-AUC by model: Logistic Regression 0.7694, Random Forest 0.7972, XGBoost 0.8059.
This is real evidence that XGBoost helps on real conversion data. It is a bank dataset with different columns, so it validates the method, not the app's exact model.

## Tests
    pip install -r requirements-dev.txt
    python -m pytest tests/test_api.py          # 9 API tests (model, validation, SHAP additivity)
    python -m uvicorn api.app:app --port 8000   # in another terminal, then:
    playwright install chromium && python tests/e2e_ui.py   # 13 browser-to-model tests

## Folders
    ml/        simulate.py, train.py, benchmark_uci.py, common.py (feature definitions shared with the API)
    model/     leadpulse_xgb.json (trained), metrics.json, benchmark_uci.json
    api/       app.py (FastAPI) and static/index.html (built frontend)
    frontend/  React + Vite source. `npm install`, then `npm run dev` (proxies /api to :8000) or `npm run build:api`
    tests/     API tests and end-to-end browser tests

## Not done yet
No login, no database: leads you add live in the browser tab only. The Node.js/MySQL backend, JWT auth, alerts and CSV
import from the design are still to do. Retrain with `python ml/train.py` after changing data (needs requirements-train.txt).
