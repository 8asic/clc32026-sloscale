from __future__ import annotations

import logging
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol, cast

import joblib
import numpy as np
from sklearn.multioutput import MultiOutputRegressor

from app.features import build_xgb_features

if TYPE_CHECKING:
    from torch import Tensor

logger = logging.getLogger(__name__)
XgbTarget = Literal["level", "change"]
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "xgboost_300_hist.joblib"


class TiRexForecaster(Protocol):
    def forecast(
        self, *, context: Tensor, prediction_length: int
    ) -> tuple[Tensor, Tensor]: ...


@dataclass(slots=True)
class ModelRegistry:
    xgboost: MultiOutputRegressor | None
    tirex: TiRexForecaster | None
    xgb_target: XgbTarget


def _load_xgboost() -> MultiOutputRegressor:
    model_path = Path(os.getenv("MODEL_PATH", str(DEFAULT_MODEL_PATH)))
    model = joblib.load(model_path)
    if not isinstance(model, MultiOutputRegressor):
        raise TypeError("The loaded XGBoost model must be a MultiOutputRegressor")
    for estimator in model.estimators_:
        estimator.set_params(device="cpu")
    return model


def _load_tirex() -> TiRexForecaster:
    from tirex import load_model

    return cast(TiRexForecaster, load_model("NX-AI/TiRex", device="cpu"))


def load_models() -> ModelRegistry:
    target = os.getenv("XGB_TARGET", "level")
    if target not in ("level", "change"):
        raise ValueError("XGB_TARGET must be 'level' or 'change'")
    xgb_target = cast(XgbTarget, target)

    try:
        xgboost_model = _load_xgboost()
    except Exception:
        logger.exception("Could not load XGBoost model")
        xgboost_model = None

    try:
        tirex_model = _load_tirex()
    except Exception:
        logger.exception("Could not load TiRex model")
        tirex_model = None

    return ModelRegistry(
        xgboost=xgboost_model,
        tirex=tirex_model,
        xgb_target=xgb_target,
    )


def predict_xgboost(
    model: MultiOutputRegressor,
    history: Sequence[float],
    minute_of_day: int,
    target: XgbTarget,
) -> tuple[float, float, float, float, float]:
    features, scale = build_xgb_features(history, minute_of_day)
    predictions = np.asarray(model.predict(features), dtype=np.float64)
    if predictions.size != 5 or not np.isfinite(predictions).all():
        raise ValueError("XGBoost must return five finite predictions")

    forecasts = predictions.reshape(-1) * scale
    if target == "change":
        forecasts += history[-1]
    return _clip_forecast(forecasts)


def predict_tirex(
    model: TiRexForecaster, history: Sequence[float]
) -> tuple[float, float, float, float, float]:
    import torch

    context = torch.tensor(history[-512:], dtype=torch.float32)[None]
    _, mean = model.forecast(context=context, prediction_length=5)
    predictions = np.asarray(mean.detach().cpu(), dtype=np.float64)
    if predictions.size != 5 or not np.isfinite(predictions).all():
        raise ValueError("TiRex must return five finite mean predictions")
    return _clip_forecast(predictions.reshape(-1))


def _clip_forecast(
    predictions: np.ndarray,
) -> tuple[float, float, float, float, float]:
    clipped = np.maximum(predictions, 0.0)
    return cast(
        tuple[float, float, float, float, float],
        tuple(float(value) for value in clipped),
    )
