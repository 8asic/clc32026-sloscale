# SLOScale: SLO-Aware Predictive Autoscaling on Kubernetes

Project for Cloud Computing (CLC3), JKU Linz, WS 2026/27.

SLOScale forecasts incoming traffic with a lightweight ML model and scales a Kubernetes workload *before* demand arrives, keeping a latency target (SLO) with fewer wasted resources than reactive autoscaling.

![SLOScale architecture](docs/figures/architecture.png)

- Proposal: [PROPOSAL.md](PROPOSAL.md)
- Status: proposal phase. Tutorial, results and lessons learned will follow here.

## Team

To be added.

## Repository layout

| Folder | Contents |
| --- | --- |
| `app/` | The service being scaled (FastAPI, Dockerfile) |
| `controller/` | SLOScale controller: SLO policy, sets HPA `minReplicas` |
| `forecaster/` | Training notebooks, feature/model code, trained model |
| `loadgen/` | Locust load generator and trace-replay shapes |
| `k8s/` | Manifests: `base/`, `baseline-hpa/`, `sloscale/` |
| `monitoring/` | Prometheus and Dynatrace setup |
| `experiments/` | Experiment runner and summarised results |
| `notebooks/` | Capacity benchmark and results analysis |
| `docs/figures/` | Diagrams for the proposal and README |
| `data/` | Local datasets (not committed) |
