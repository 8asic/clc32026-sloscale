# sloscale-forecaster

FastAPI service that predicts requests per minute for the next five minutes.
It serves the saved XGBoost model for histories of 15-59 minutes and TiRex for
histories of at least 60 minutes (capped at the latest 512 values). Shorter
histories use a last-value forecast. A model inference failure falls back to
the next simpler model.

## Models and notebook results

The training and evaluation experiments are in `CC_MODEL.ipynb`. The saved
`models/xgboost_300_hist.joblib` model was trained on HTTP invocation data:
days 1–7 for training and day 8 for testing, using the 200 busiest applications.
Each example uses 15 past minutes to predict the next five. XGBoost is a
five-output `MultiOutputRegressor` with 300 histogram-based trees per output.
Training normalizes each row by `mean(last 15) + 1`; features also include the
minute-of-day sine/cosine and `log1p` of that scale. The service recreates these
features at inference. The notebook's later raw-lag experiment is separate and
is not the saved model used by this service.

On the notebook's full day-8 sliding-window test set, XGBoost achieved MAE
72.41, MSE 163,336, and R2 0.993. For the shared comparison at forecast origins
every 30 minutes, with at least 512 minutes of prior history, the notebook
reported:

| Model / context | MAE | MSE |
| --- | ---: | ---: |
| TiRex, 60 minutes | 58.78 | 59,864 |
| TiRex, 512 minutes | 50.96 | 42,551 |
| XGBoost | 83.09 | 180,686 |
| Last value | 93.01 | 147,683 |

These are notebook experiment results, not a production performance guarantee.
The notebook also measured about 0.52 seconds for one CPU TiRex forecast.

## Run locally

From this directory, create and activate a Python 3.11 virtual environment:

```sh
python -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The XGBoost model is loaded from `models/xgboost_300_hist.joblib`. TiRex weights
are downloaded on the first local start. Set `MODEL_PATH` to use another
XGBoost model file, or `XGB_TARGET=change` if it predicts deltas instead of
levels.

## API

`POST /forecast` accepts up to 2,000 finite, non-negative values, oldest first.
`minute_of_day` is the time of the latest history value (0-1439); omit it or
send `null` to use the current UTC minute.

```sh
curl -X POST http://localhost:8000/forecast \
  -H "Content-Type: application/json" \
  -d '{"history":[12,15,14,18,17,20,22,19,21,24,23,26,25,28,30],"minute_of_day":600}'
```

The response contains five non-negative forecasts, the model used,
`history_used`, and `latency_ms`. `GET /health` reports whether each model
loaded successfully.

## Docker

Build from this directory with `docker build -t sloscale-forecaster .`, then
run with `docker run --rm -p 8000:8000 sloscale-forecaster`. The image bundles
the XGBoost model and downloads TiRex weights at build time, so the service can
start with Hugging Face offline mode enabled.
