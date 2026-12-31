from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter

from fastapi import FastAPI, Request
from starlette.concurrency import run_in_threadpool

from app.models import ModelRegistry, load_models, predict_tirex, predict_xgboost
from app.schemas import (
    FiveForecasts,
    ForecastModelName,
    ForecastRequest,
    ForecastResponse,
    HealthResponse,
)

request_logger = logging.getLogger("sloscale_forecaster.requests")
if not request_logger.handlers:
    request_handler = logging.StreamHandler()
    request_handler.setFormatter(logging.Formatter("%(message)s"))
    request_logger.addHandler(request_handler)
request_logger.setLevel(logging.INFO)
request_logger.propagate = False


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    application.state.models = load_models()
    yield


app = FastAPI(title="sloscale-forecaster", lifespan=lifespan)


def _last_value_forecast(history: Sequence[float]) -> FiveForecasts:
    value = history[-1] if history else 0.0
    return (value, value, value, value, value)


def _forecast_with_fallback(
    history: Sequence[float], minute_of_day: int, models: ModelRegistry
) -> tuple[FiveForecasts, ForecastModelName, int, list[str]]:
    if len(history) >= 60:
        candidates: tuple[ForecastModelName, ...] = ("tirex", "xgboost", "last_value")
    elif len(history) >= 15:
        candidates = ("xgboost", "last_value")
    else:
        candidates = ("last_value",)

    failures: list[str] = []
    for model_name in candidates:
        try:
            if model_name == "tirex" and models.tirex is not None:
                return (
                    predict_tirex(models.tirex, history),
                    "tirex",
                    min(len(history), 512),
                    failures,
                )
            if model_name == "xgboost" and models.xgboost is not None:
                return (
                    predict_xgboost(
                        models.xgboost, history, minute_of_day, models.xgb_target
                    ),
                    "xgboost",
                    15,
                    failures,
                )
            if model_name == "last_value":
                return _last_value_forecast(history), "last_value", min(len(history), 1), failures
            failures.append(f"{model_name}:not_loaded")
        except Exception as error:
            failures.append(f"{model_name}:{type(error).__name__}")

    raise RuntimeError("No forecast model could produce a forecast")


@app.post("/forecast", response_model=ForecastResponse)
async def forecast(payload: ForecastRequest, request: Request) -> ForecastResponse:
    started = perf_counter()
    minute_of_day = payload.minute_of_day
    if minute_of_day is None:
        now = datetime.now(timezone.utc)
        minute_of_day = now.hour * 60 + now.minute

    models: ModelRegistry = request.app.state.models
    values, used_model, history_used, failures = await run_in_threadpool(
        _forecast_with_fallback, payload.history, minute_of_day, models
    )
    values = (
        round(values[0], 2),
        round(values[1], 2),
        round(values[2], 2),
        round(values[3], 2),
        round(values[4], 2),
    )
    latency_ms = (perf_counter() - started) * 1000.0
    request_logger.info(
        json.dumps(
            {
                "history_length": len(payload.history),
                "model": used_model,
                "forecasts": values,
                "latency_ms": latency_ms,
                "fallbacks": failures,
            },
            separators=(",", ":"),
            allow_nan=False,
        )
    )
    return ForecastResponse(
        forecast=values,
        model=used_model,
        history_used=history_used,
        latency_ms=latency_ms,
    )


@app.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    models: ModelRegistry = request.app.state.models
    return HealthResponse(
        status="ok",
        xgboost_loaded=models.xgboost is not None,
        tirex_loaded=models.tirex is not None,
    )
