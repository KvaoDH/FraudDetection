from __future__ import annotations

import logging
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

try:
    from backend.predictor import SpamPredictor
except ImportError:
    from predictor import SpamPredictor


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Spam / Phishing Detection API",
    version="1.0.2",
    description="FastAPI backend for spam, phishing, and account takeover detection.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

predictor: Optional[SpamPredictor] = None
predictor_init_error: Optional[str] = None

try:
    predictor = SpamPredictor()
    logger.info("SpamPredictor initialized successfully.")
except Exception as exc:
    predictor_init_error = str(exc)
    logger.exception("Failed to initialize SpamPredictor")


class AnalyzeRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)


class DatasetStats(BaseModel):
    total_messages: int
    ham_count: int
    spam_count: int
    ham_percentage: float
    spam_percentage: float


class AnalyzeResponse(BaseModel):
    prediction: str
    label: str
    confidence: str
    reasons: list[str]
    dataset_stats: DatasetStats


@app.get("/")
def root():
    return {"message": "Backend API is running."}


@app.get("/api/health")
def health():
    return {
        "status": "ok" if predictor is not None else "degraded",
        "predictor_ready": predictor is not None,
        "predictor_error": predictor_init_error,
    }


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(payload: AnalyzeRequest):
    if predictor is None:
        raise HTTPException(
            status_code=500,
            detail=f"Predictor is not available: {predictor_init_error or 'Unknown initialization error.'}",
        )

    try:
        result = predictor.predict(payload.message)

        if not isinstance(result, dict):
            raise ValueError("Predictor returned an invalid response format.")

        required_fields = {
            "prediction",
            "label",
            "confidence",
            "reasons",
            "dataset_stats",
        }
        missing_fields = required_fields.difference(result.keys())
        if missing_fields:
            raise ValueError(
                f"Predictor response is missing required fields: {sorted(missing_fields)}"
            )

        if not isinstance(result["reasons"], list):
            raise ValueError("Predictor response field 'reasons' must be a list.")

        if not isinstance(result["dataset_stats"], dict):
            raise ValueError("Predictor response field 'dataset_stats' must be a dict.")

        return result

    except ValueError as exc:
        logger.warning("Validation error during analyze: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Analyze failed with unexpected error")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to analyze the message: {str(exc)}",
        ) from exc


@app.get("/api/example/{example_type}")
def random_example(example_type: str):
    if predictor is None:
        raise HTTPException(
            status_code=500,
            detail=f"Predictor is not available: {predictor_init_error or 'Unknown initialization error.'}",
        )

    example_type = example_type.strip().lower()

    if example_type not in {"spam", "safe", "phishing"}:
        raise HTTPException(
            status_code=400,
            detail="example_type must be 'spam', 'safe', or 'phishing'.",
        )

    try:
        return predictor.get_random_example(example_type)
    except ValueError as exc:
        logger.warning("Example lookup failed: %s", exc)
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to load a random example")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to load a random example: {str(exc)}",
        ) from exc