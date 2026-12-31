# sloscale-forecaster

FastAPI service that forecasts request volume for the next five minutes. It uses
last-value forecasts for short histories, XGBoost for 15-59 observations, and
TiRex for histories of at least 60 observations.

## Run locally

From this directory, create and activate a Python 3.11 virtual environment, then
install the pinned dependencies:

```sh
python -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The service loads the XGBoost model from `models/xgboost_300_hist.joblib` and
downloads TiRex weights on its first start. Set `MODEL_PATH` to override the
XGBoost model file, or `XGB_TARGET=change` if it predicts deltas instead of levels.

## Example

```sh
curl -X POST http://localhost:8000/forecast \
  -H "Content-Type: application/json" \
  -d '{"history":[12,15,14,18,17,20,22,19,21,24,23,26,25,28,30],"minute_of_day":600}'
```

Build and run the image with `docker build -t sloscale-forecaster .` and
`docker run --rm -p 8000:8000 sloscale-forecaster`. The image downloads TiRex
weights during its build and starts with Hugging Face offline mode enabled.
