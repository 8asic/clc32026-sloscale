# sloscale-forecaster

FastAPI service that forecasts requests per minute for the next five minutes.
It uses the saved XGBoost model for histories of 15-59 minutes and TiRex for
histories of at least 60 minutes (using up to the latest 512 values). Shorter
histories use the last observed value. If a model inference fails, the service
falls back to the next simpler model.

## Current XGBoost model

The service loads `models/xgb_level_v2.joblib`; its training metadata is in
`models/xgb_level_v2.json`. The level-target model uses 15 recent values to
predict the next five. For each row, it scales the 15 lags by their mean plus
one, then adds the time-of-day sine and cosine and `log1p` of the scale.
`minute_of_day` refers to the latest lag.

The training metadata records days 1-7, random seed 42, and a dataset of the
200 busiest applications plus 200 random applications with more than 1,440
requests over those days. The artifact was trained with XGBoost 3.4.1 and
scikit-learn 1.6.1. The v2 evaluation results and comparisons with v1 and
last-value forecasts are documented in [models/README.md](./models/README.md).

## Run locally

Use Python 3.12, create and activate a virtual environment, then install the
pinned dependencies:

```sh
python -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The XGBoost artifact is loaded from `models/xgb_level_v2.joblib`. TiRex weights
are downloaded on the first local start. Set `MODEL_PATH` to use a different
XGBoost artifact. `XGB_TARGET` defaults to `level`; use `change` only for a
model trained to predict deltas.

## API

`POST /forecast` accepts up to 2,000 finite, non-negative history values,
oldest first. `minute_of_day` is the time of the latest history value
(0-1439); omit it or send `null` to use the current UTC minute.

```sh
curl -X POST http://localhost:8000/forecast \
  -H "Content-Type: application/json" \
  -d '{"history":[12,15,14,18,17,20,22,19,21,24,23,26,25,28,30],"minute_of_day":600}'
```

The response contains five non-negative forecasts, rounded to two decimal
places, the model used, `history_used`, and `latency_ms`. `GET /health` reports
whether each model loaded successfully.

## Docker

From this directory, build and run the image:

```sh
docker build -t sloscale-forecaster .
docker run --rm -p 8000:8000 sloscale-forecaster
```

The image uses Python 3.12, bundles `xgb_level_v2.joblib`, and downloads TiRex
weights at build time so it can start with Hugging Face offline mode enabled.
