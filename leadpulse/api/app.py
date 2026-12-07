"""LeadPulse scoring API. Serves the trained XGBoost model and the web interface.

    python -m uvicorn api.app:app --port 8000      (run from the project folder)

Endpoints
    GET  /api/health             liveness + model version
    GET  /api/model              model card: data used, test metrics, real-data benchmark
    POST /api/leads/score        one lead  -> score, tier, factors (TreeSHAP)
    POST /api/leads/score-batch  many leads
"""
import json, math, pathlib, sys
import numpy as np
import xgboost as xgb
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))
from common import BUDGETS, SOURCES, INDUSTRIES, FEATURES, FACTOR_GROUPS, encode_row  # noqa: E402

MODEL_PATH = ROOT / "model" / "leadpulse_xgb.json"
if not MODEL_PATH.exists():
    raise RuntimeError(f"Model file not found: {MODEL_PATH}. Run: python ml/train.py")
booster = xgb.Booster(); booster.load_model(str(MODEL_PATH))
METRICS = json.loads((ROOT / "model" / "metrics.json").read_text(encoding="utf-8"))
_bench = ROOT / "model" / "benchmark_uci.json"
BENCHMARK = json.loads(_bench.read_text(encoding="utf-8")) if _bench.exists() else None
GROUP_IDX = {name: [FEATURES.index(c) for c in cols] for name, cols in FACTOR_GROUPS.items()}

app = FastAPI(title="LeadPulse AI scoring API", version=METRICS["model_version"])
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])

class Lead(BaseModel):
    industry: str
    budget: str
    source: str
    days: int = Field(ge=0, le=365, description="days since last contact")
    open: float = Field(ge=0, le=1, description="share of emails opened")
    pages: int = Field(ge=0, le=500, description="website pages viewed")

    @field_validator("industry")
    @classmethod
    def _ind(cls, v):
        if v not in INDUSTRIES: raise ValueError(f"industry must be one of {INDUSTRIES}")
        return v
    @field_validator("budget")
    @classmethod
    def _bud(cls, v):
        if v not in BUDGETS: raise ValueError(f"budget must be one of {BUDGETS}")
        return v
    @field_validator("source")
    @classmethod
    def _src(cls, v):
        if v not in SOURCES: raise ValueError(f"source must be one of {SOURCES}")
        return v

class Batch(BaseModel):
    leads: list[Lead] = Field(min_length=1, max_length=500)

def tier(score: int) -> str:
    return "hot" if score >= 70 else "warm" if score >= 40 else "cold"

def score_leads(leads):
    X = np.array([encode_row(l.industry, l.budget, l.source, l.days, l.open, l.pages) for l in leads])
    contribs = booster.predict(xgb.DMatrix(X, feature_names=FEATURES), pred_contribs=True)  # TreeSHAP, log-odds
    out = []
    for row in contribs:
        bias = float(row[-1]); margin = float(row.sum()); prob = 1 / (1 + math.exp(-margin))
        factors = [{"n": n, "v": round(float(sum(row[i] for i in idx)), 3)} for n, idx in GROUP_IDX.items()]
        factors.sort(key=lambda f: abs(f["v"]), reverse=True)
        s = int(round(prob * 100))
        out.append({"score": s, "tier": tier(s), "probability": round(prob, 4), "factors": factors,
                    "base_margin": round(bias, 4), "base_score": int(round(100 / (1 + math.exp(-bias)))),
                    "model_version": METRICS["model_version"]})
    return out

@app.get("/api/health")
def health():
    return {"status": "ok", "model_version": METRICS["model_version"]}

@app.get("/api/model")
def model_card():
    return {"metrics": METRICS, "real_data_benchmark": BENCHMARK, "features": FEATURES}

@app.post("/api/leads/score")
def score_one(lead: Lead):
    return score_leads([lead])[0]

@app.post("/api/leads/score-batch")
def score_batch(batch: Batch):
    return {"results": score_leads(batch.leads)}

# The web interface (built React app). Mounted last so /api/* routes win.
STATIC = ROOT / "api" / "static"
if (STATIC / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="web")
