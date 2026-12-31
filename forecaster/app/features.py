from __future__ import annotations

from collections.abc import Sequence

import numpy as np

WINDOW_SIZE = 15
FEATURE_COUNT = 18


def build_xgb_features(
    history: Sequence[float], minute_of_day: int
) -> tuple[np.ndarray, float]:
    """Build one inference row using the training-time feature order and scaling."""
    if len(history) < WINDOW_SIZE:
        raise ValueError(f"XGBoost requires at least {WINDOW_SIZE} history values")
    if not 0 <= minute_of_day < 1440:
        raise ValueError("minute_of_day must be between 0 and 1439")

    lags = np.asarray(history[-WINDOW_SIZE:], dtype=np.float64)
    scale = float(np.mean(lags) + 1.0)
    angle = 2.0 * np.pi * minute_of_day / 1440.0
    features = np.concatenate(
        (
            lags / scale,
            np.asarray(
                [np.sin(angle), np.cos(angle), np.log1p(scale)],
                dtype=np.float64,
            ),
        )
    )
    return features.astype(np.float32).reshape(1, FEATURE_COUNT), scale
