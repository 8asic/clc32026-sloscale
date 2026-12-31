# Forecast model

The service currently uses `xgb_level_v2.joblib`. Its training configuration is
recorded in `xgb_level_v2.json`. The model predicts the next five minutes from
the previous 15, using a level target, per-row scaling, and time-of-day
features.

## Evaluation results

| Traffic subset | v2 MAE | v2 MSE | Comparison |
| --- | ---: | ---: | --- |
| Busy apps | 69.67 | 144,110 | v1: MAE 68.14, MSE 174,621; last value: MAE 80.18, MSE 166,537 |
| All selected apps | 37.42 | 90,452 | Slightly better than v1 on both metrics; last value MSE is 85,274 |
| Quiet windows | 1.90 | 847 | v1: MAE 5.84, MSE 4,633; last value: MAE 1.51, MSE 485 |

On busy apps, v2 has lower MSE than both v1 and last value, with slightly
higher MAE than v1. On all selected apps, v2 slightly improves on v1 for both
metrics, while last value has lower MSE. On quiet windows, v2 improves
substantially over v1, but last value has lower errors.

For all-zero input, v2 predicts about 3 requests per minute, flat; v1 rises to
about 10. Overall, v2 makes fewer large errors on busy traffic and behaves
sensibly when idle. Whether that improvement is sufficient should be assessed
with the pod over-scaling check.
