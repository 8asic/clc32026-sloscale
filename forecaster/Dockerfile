FROM python:3.11-slim

WORKDIR /service

RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 && \
    rm -rf /var/lib/apt/lists/*

ENV HF_HOME=/opt/huggingface \
    MODEL_PATH=/service/models/xgboost_300_hist.joblib \
    PYTHONUNBUFFERED=1 \
    XGB_TARGET=level

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p "$HF_HOME" && \
    HF_HUB_OFFLINE=0 python -c \
    "from tirex import load_model; load_model('NX-AI/TiRex', device='cpu')"

ENV HF_HUB_OFFLINE=1

COPY app ./app
COPY models/xgboost_300_hist.joblib ./models/xgboost_300_hist.joblib

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
