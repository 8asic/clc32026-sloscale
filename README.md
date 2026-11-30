# SLOScale: SLO-Aware Predictive Autoscaling on Kubernetes

Group project for Cloud Computing (CLC3), JKU Linz, WS 2026/27.

SLOScale forecasts incoming traffic with a lightweight ML model and scales a Kubernetes workload *before* demand arrives, keeping a latency target (SLO) with fewer wasted resources than reactive autoscaling. It sets the Horizontal Pod Autoscaler's `minReplicas` ahead of predicted demand, while the HPA stays active as a reactive safety net.

![SLOScale architecture](docs/figures/architecture.png)

## Project proposal

The full proposal is in [PROPOSAL.md](PROPOSAL.md). Quick links:

- [Goal and research question](PROPOSAL.md#2-goal-and-research-question)
- [Approach](PROPOSAL.md#4-approach) and [architecture](PROPOSAL.md#5-architecture)
- [Evaluation plan](PROPOSAL.md#6-evaluation-plan)
- [Open questions](PROPOSAL.md#7-open-questions)
- [Milestones and responsibilities](PROPOSAL.md#8-milestones-and-responsibilities)

## Status

Milestone [M0 Setup](PROPOSAL.md#8-milestones-and-responsibilities): proposal submitted, repository structure in place. Next is M1: the application running on Kubernetes with Prometheus and Dynatrace. The reproduction tutorial, results and lessons learned will be added here as the project progresses.

## Team

Every member works across all workstreams; each workstream has one lead.

| Workstream | Lead |
| --- | --- |
| Platform (Kubernetes, CI, monitoring) | Beibarys Abissatov |
| Forecasting (traces, XGBoost model) | Abdalaziz Ayoub |
| App & experiments (application, load generation, benchmarks) | Marko Jezidžić |
| Scaling decision (SLO policy, controller) | Jeronim Bašić |

## Repository layout

| Folder | Contents |
| --- | --- |
| [`app/`](app/) | The service being scaled (FastAPI, Dockerfile) |
| [`controller/`](controller/) | SLOScale controller: SLO policy, sets HPA `minReplicas` |
| [`forecaster/`](forecaster/) | Training notebooks, feature and model code, trained model |
| [`loadgen/`](loadgen/) | Locust load generator and trace-replay shapes |
| [`k8s/`](k8s/) | Manifests: `base/`, `baseline-hpa/`, `sloscale/` |
| [`monitoring/`](monitoring/) | Prometheus and Dynatrace setup |
| [`experiments/`](experiments/) | Experiment runner and summarised results |
| [`notebooks/`](notebooks/) | Capacity benchmark and results analysis |
| [`docs/figures/`](docs/figures/) | Diagrams for the proposal and README |
| `data/` | Local datasets (not committed) |
