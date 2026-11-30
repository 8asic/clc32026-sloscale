"""Central parameters for data preparation and forecaster training."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # repository root
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "forecaster" / "models"

RESAMPLE_SECONDS = 15        # time resolution of the replayed trace
HORIZON_SECONDS = 90         # forecast horizon h (set from measured pod start-up)
LOOKBACK_STEPS = 40          # history used as features (40 x 15 s = 10 min)
QUANTILE = 0.9               # cautious forecast used by the controller
RANDOM_SEED = 42
