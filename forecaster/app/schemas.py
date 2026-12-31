from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

NonNegativeFiniteFloat = Annotated[float, Field(ge=0, allow_inf_nan=False)]
FiveForecasts = tuple[float, float, float, float, float]
ForecastModelName = Literal["last_value", "xgboost", "tirex"]


class ForecastRequest(BaseModel):
    history: list[NonNegativeFiniteFloat] = Field(max_length=2000)
    minute_of_day: int | None = Field(default=None, ge=0, le=1439)


class ForecastResponse(BaseModel):
    forecast: FiveForecasts
    model: ForecastModelName
    history_used: int
    latency_ms: float


class HealthResponse(BaseModel):
    status: Literal["ok"]
    xgboost_loaded: bool
    tirex_loaded: bool
