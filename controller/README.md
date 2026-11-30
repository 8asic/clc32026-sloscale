# controller
SLOScale controller: reads metrics from Prometheus, gets a forecast, applies the SLO policy and sets the HPA's `minReplicas` every 15 s. Code in `src/`, plus `Dockerfile` and `requirements.txt`.
