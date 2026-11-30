# SLOScale: SLO-Aware Predictive Autoscaling on Kubernetes

**Course:** Cloud Computing (CLC3), JKU Linz, WS 2026/27

| **Beibarys Abissatov** | **Abdalaziz Ayoub** | **Jeronim Bašić** | **Marko Jezidžić** |
| :---: | :---: | :---: | :---: |
| K12247487 | K12341559 | K12338065 | K12314221 |

SLOScale is a predictive autoscaler for Kubernetes. It forecasts incoming traffic with a lightweight ML model, converts the forecast into the number of replicas needed to keep a latency target (SLO), and provisions them *before* demand arrives. We compare it against Kubernetes' standard reactive autoscaler on a containerised inference API, monitored end to end with Dynatrace, using replayed real-world workload traces.

**Contents:** [1 Motivation](#1-motivation) · [2 Goal](#2-goal-and-research-question) · [3 Related work](#3-related-work) · [4 Approach](#4-approach) · [5 Architecture](#5-architecture) · [6 Evaluation](#6-evaluation-plan) · [7 Open questions](#7-open-questions) · [8 Milestones](#8-milestones-and-responsibilities) · [9 Deliverables](#9-deliverables-and-success-criteria) · [10 Scope and risks](#10-scope-and-risks) · [References](#references)

## 1. Motivation

Cloud applications face traffic that changes over the day, with recurring peaks and sudden bursts. Kubernetes' Horizontal Pod Autoscaler (HPA) is reactive: it adds replicas only after CPU utilisation has already risen. New pods then need time to start and become ready, so users experience high latency exactly when demand is growing.

The common workaround is over-provisioning: running more replicas than needed at all times. This protects latency but wastes resources and money, which undermines the main promise of the cloud, elasticity.

Much of this traffic is predictable. If an autoscaler can anticipate demand a few minutes ahead and knows how much load one replica can handle within the latency target, it can scale before the peak instead of after it ([Figure 1](#figure-1)).

<a id="figure-1"></a>
![Reactive vs predictive capacity](docs/figures/reactive_vs_predictive.png)

*Figure 1. Reactive scaling adds capacity only after demand has risen, leaving periods where capacity is below demand (shaded); the first gap is the time needed to detect the rise and start new pods. Predictive scaling provisions ahead of the forecast rise. Illustrative.*

## 2. Goal and research question

**Research question:** Can a lightweight ML-based, SLO-aware autoscaling policy reduce latency violations and improve resource efficiency compared with conventional reactive Kubernetes autoscaling?

To answer it, we will:

1. Deploy a containerised, CPU-bound inference API on Kubernetes with full observability (Dynatrace, Prometheus).
2. Train a lightweight forecaster (XGBoost) on public cloud workload traces and show it beats naive baselines.
3. Measure the API's capacity per replica under a p95 latency SLO (working value 250 ms, fixed by the capacity benchmark; see [§7](#7-open-questions)).
4. Build a controller that turns forecasts and capacity into proactive scaling decisions.
5. Compare fixed provisioning, tuned HPA and SLOScale under identical, repeatable replayed workloads.

## 3. Related work

Reactive horizontal scaling is the default in Kubernetes: the [Horizontal Pod Autoscaler](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/) adjusts replicas from observed metrics such as CPU. [KEDA](https://keda.sh/) extends it with event-driven triggers such as queue length, but still responds to load that has already arrived.

Predictive scaling exists in commercial clouds. [Amazon EC2 Auto Scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/ec2-auto-scaling-predictive-scaling.html) analyses historical load to detect daily or weekly patterns and launches instances ahead of forecast demand. At very large scale, Google's [Autopilot](https://research.google/pubs/autopilot-workload-autoscaling-at-google-scale/) automatically sets replica counts and per-task resource limits from historical usage.

SLOScale brings the predictive idea to Kubernetes pods in a lightweight, transparent form, and ties it to an explicit latency SLO and a measured capacity per replica instead of a CPU target.

## 4. Approach

SLOScale works in two phases.

**Offline.** We preprocess a public request-rate trace (planned: the Alibaba microservices trace 2022; see [§7](#7-open-questions)), engineer features from the recent past (last values, rolling means, trends, variability) and train an XGBoost model to predict request rate a few minutes ahead. A benchmark of the application at increasing load gives the **capacity per replica**: the highest request rate one replica serves while keeping the SLO.

**Application.** The service being scaled is a CPU-bound HTTP API with a fixed CPU limit per pod. We plan to use an image-classification API (FastAPI and MobileNet); a synthetic matrix-computation API with tunable cost per request is the alternative (see [§7](#7-open-questions)).

**Online.** Every 15 seconds the SLOScale controller:

1. reads the current request rate, p95 latency and ready replicas from Prometheus,
2. forecasts demand for the next horizon *h* (at least pod start-up time plus one control interval),
3. computes the replicas needed to serve that demand within the SLO, with headroom,
4. writes this number as the HPA's `minReplicas`.

$$
n_{\min} = \left\lceil \frac{\hat{\lambda}_{p90}(t+h)}{\mu_{\mathrm{SLO}} \cdot u} \right\rceil
$$

Here $\hat{\lambda}$ is the cautious (90th-percentile) forecast, $\mu$ the capacity per replica at the SLO, and $u$ a headroom factor (working value 0.7, so each replica is planned at 70% of its SLO capacity; calibrated in pilot runs, see [§7](#7-open-questions)). This factor is separate from the CPU target the HPA uses.

Setting `minReplicas` rather than replacing the HPA is a deliberate design choice. The HPA stays active as a reactive safety net for bursts the forecast misses, the two never fight over the replica count, and the comparison isolates exactly what prediction adds. Rate limits and a scale-down cooldown prevent oscillation; every decision is logged with its inputs for analysis.

We plan to run the forecaster as a library inside the controller, as in [Figure 2](#figure-2); a separate forecast service is the alternative if the workstreams need a cleaner interface (see [§7](#7-open-questions)).

## 5. Architecture

The system runs on a single-node Kubernetes cluster (minikube). The load generator runs outside the cluster so it does not compete with the pods for CPU. The controller reads metrics from Prometheus, which is fast enough for a 15-second loop; Dynatrace provides observability, dashboards and SLO tracking for the whole system.

<a id="figure-2"></a>
![SLOScale architecture](docs/figures/architecture.png)

*Figure 2. SLOScale architecture, one 15-second control cycle. (1) Locust sends requests through the Service to the pods. (2) Prometheus collects request rate, latency and replica counts (dashed). (3) The controller reads them, forecasts demand and computes the replicas needed. (4) It writes this number as the HPA's minReplicas. (5) The HPA scales the pods, adding more on CPU if load exceeds the forecast. (6) OneAgent sends telemetry to Dynatrace (dotted). (M) The trained model comes from the offline phase.*

| Component | Technology | Role |
| --- | --- | --- |
| Application | Python, FastAPI, Docker | The service being scaled; fixed CPU limit per pod |
| Load generator | Locust, custom trace-replay shape | Replays scaled real-world traffic as HTTP requests |
| Orchestration | Kubernetes (minikube), Deployment, Service, HPA | Runs and scales the application; HPA is the reactive baseline and safety net |
| Metrics | Prometheus, kube-state-metrics, metrics-server | Request rate, p95 latency, replicas for the control loop |
| Observability | Dynatrace Operator, OneAgent, Dynatrace platform | Traces, dashboards, SLO and problem tracking |
| Forecaster | pandas, XGBoost, Jupyter | Predicts request rate *h* seconds ahead |
| Controller | Python, Kubernetes client | SLO-aware policy; sets HPA `minReplicas` every 15 s |
| CI | GitHub Actions, container registry | Tests, builds and publishes images |

## 6. Evaluation plan

We replay identical traffic for each strategy and repeat every run at least three times, reporting medians and spread.

|  | Fixed replicas | Tuned HPA (reactive) | SLOScale (HPA + predictive `minReplicas`) |
| --- | --- | --- | --- |
| Rising workload | 3 runs | 3 runs | 3 runs |
| Fluctuating workload | 3 runs | 3 runs | 3 runs |
| Unexpected spike | 3 runs | 3 runs | 3 runs |

**Metrics:** p95 latency; time and share of requests violating the SLO; failed requests; replica-minutes (resource cost); number of scaling actions; reaction time to load changes; forecast error (MAE) against last-value and moving-average baselines.

**Fairness:** the HPA is tuned rather than left at defaults; every pod has the same fixed CPU limit; pod start-up time is measured and reported, since the benefit of prediction depends on it. The unexpected spike is included on purpose: it tests that SLOScale is no worse than reactive scaling when the forecast cannot help.

## 7. Open questions

The approach above is fixed. The points below are left open on purpose, because they depend on early measurements or on access we are still arranging. For each, the first option is the current plan used throughout this proposal, and the last columns say how we decide and at which milestone ([§8](#8-milestones-and-responsibilities)).

### Design choices

| Question | Options (first = current plan) | How we decide | Settled at |
| --- | --- | --- | --- |
| Workload dataset | Alibaba microservices trace 2022 · Azure Functions trace 2019 | Clearer daily patterns at a resolution usable for 15-second replay | [M1](#m1) |
| Application | Image-classification API (FastAPI, MobileNet) · synthetic matrix-computation API | Stable cost per request and realistic pod start-up time | [M1](#m1) |
| Forecaster placement | Library inside the controller · separate forecast service | Whether the two workstreams need an independent interface | [M1](#m1) |
| Load generator location | A team member's second laptop · small cloud VM | Sustains the peak replay rate without being CPU-bound itself | [M2](#m2) |
| Monitoring access | Extended course Dynatrace environment · 15-day trial timed to the experiment window | Lecturers' answer | [M1](#m1) |
| Cloud validation run | None (local only) · Oracle Cloud ARM free tier · GKE/AKS with student credits | Only if time remains after integration | [M3](#m3) |

### Parameters calibrated by measurement

| Parameter | Working value | Fixed by | Settled at |
| --- | --- | --- | --- |
| SLO threshold | p95 below 250 ms | Capacity benchmark: single-replica latency at low load plus a margin | [M2](#m2) |
| Capacity per replica (μ) | measured | Capacity benchmark | [M2](#m2) |
| Forecast horizon (h) | 90 s | Measured pod start-up time plus one control interval | [M2](#m2) |
| Headroom factor (u) | 0.7 | Pilot runs on the rising workload | [M3](#m3) |

### Evaluation thresholds

The success thresholds (how much less SLO-violation time, at how much extra replica-minutes) are fixed at [M3](#m3), after the first tuned-HPA baseline runs and before any SLOScale run, so they cannot be fitted to the results. Starting point: at least 30% less violation time for at most 10% more replica-minutes.

## 8. Milestones and responsibilities

We all want hands-on experience with every layer of the system, so every member works across all four workstreams: we pair on tasks and rotate, so that each of us implements part of the platform, the forecaster, the application and the controller. To keep ownership clear, each workstream has one lead who coordinates it, reviews its changes, keeps its interface stable and presents it at the end.

| Workstream | Lead | Scope |
| --- | --- | --- |
| Platform | **Beibarys Abissatov** | Kubernetes cluster and manifests, CI, Prometheus, Dynatrace, tuned HPA baseline |
| Forecasting | **Abdalaziz Ayoub** | Trace preparation, features, XGBoost model, baseline comparison |
| App & experiments | **Marko Jezidžić** | Application and Docker image, Locust trace replay, capacity benchmark, experiment runs and analysis |
| Scaling decision | **Jeronim Bašić** | SLO policy, controller, decision log |

Milestones follow the dependencies of the system: each starts once the previous one's exit criterion is met. Only the course deadlines are fixed dates; we aim to reach [M3](#m3) before the holiday break so the experiments have enough time.

| Milestone | Done when | Date |
| --- | --- | --- |
| <a id="m0"></a>M0 Setup | Proposal submitted; repository, shared interfaces (metric names, forecast input and output, configuration) and leads agreed | 2 Dec 2026 |
| <a id="m1"></a>M1 Foundations | Application runs on Kubernetes with Prometheus and Dynatrace; trace data prepared; controller skeleton reads metrics | |
| <a id="m2"></a>M2 Calibration | Capacity per replica and pod start-up time measured; forecaster beats the baselines; tuned HPA baseline runs | |
| <a id="m3"></a>M3 Integration | SLOScale scales the application end to end on one workload; headroom and success thresholds fixed ([§7](#7-open-questions)) | before the holidays |
| <a id="m4"></a>M4 Experiments | All 27 runs of the [evaluation plan](#6-evaluation-plan) completed and analysed | |
| <a id="m5"></a>M5 Submission | [Deliverables](#9-deliverables-and-success-criteria) in the repository | 6 Jan 2027 |
| <a id="m6"></a>M6 Presentation | Live demo, each member presents the workstream they led | 13 Jan 2027 |

## 9. Deliverables and success criteria

**Deliverables** (in the GitHub repository):

- Kubernetes manifests, Dockerfiles and CI workflow for the full system
- The trained forecaster with its training notebook and baseline comparison
- The SLOScale controller with its configuration and decision logs
- The experiment runner, raw results and an analysis notebook with figures
- A README with a step-by-step reproduction tutorial, results summary and lessons learned
- A live demo comparing HPA and SLOScale on the Dynatrace dashboard, with a recorded backup

**Success criteria.** The project answers the research question either way. Our hypothesis is that on the predictable workloads (rising and fluctuating) SLOScale clearly reduces SLO-violation time compared with the tuned HPA at a small extra cost in replica-minutes, and that on the unexpected spike it performs no worse than the HPA. The numeric thresholds are fixed before the SLOScale runs (see [§7](#7-open-questions)). The forecaster must beat the last-value and moving-average baselines in MAE.

## 10. Scope and risks

**In scope:** everything listed under [deliverables](#9-deliverables-and-success-criteria), on a single-node cluster. **Out of scope:** vertical scaling, multi-node cluster autoscaling and production-grade security hardening.

**Possible extensions, only after the [integration milestone](#m3):** headroom that adapts to how fast the SLO error budget is being used, and one validation run in a managed cloud (see [§7](#7-open-questions)).

| Risk | Mitigation |
| --- | --- |
| All pods share one machine's CPU, so more replicas may not add capacity | Fixed CPU limit per pod; maximum replicas sized to the free CPU; load generator outside the cluster |
| Pods start so quickly that prediction gains little | Measure start-up time early; realistic warm-up at start; report results relative to start-up time |
| Monitoring access must cover the whole experiment period | Agree access early (see [§7](#7-open-questions)); Prometheus records the same core metrics as a fallback |
| Replayed traces distort traffic dynamics | Document scaling and time-compression factors; train and test the forecaster at the replay resolution |
| Integration takes longer than planned | Shared interfaces agreed in week 1; HPA baseline working before the custom controller; [integration milestone](#m3) with buffer before experiments |

## References

- [K. Rzadca et al., "Autopilot: Workload Autoscaling at Google," EuroSys 2020](https://research.google/pubs/autopilot-workload-autoscaling-at-google-scale/)
- [Amazon Web Services, Predictive scaling for Amazon EC2 Auto Scaling](https://docs.aws.amazon.com/autoscaling/ec2/userguide/ec2-auto-scaling-predictive-scaling.html)
- [Kubernetes documentation, Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
- [KEDA: Kubernetes Event-driven Autoscaling](https://keda.sh/)
- [Alibaba cluster trace program (microservices trace 2022)](https://github.com/alibaba/clusterdata)
- [Azure public dataset (Azure Functions trace 2019)](https://github.com/Azure/AzurePublicDataset)
- [Dynatrace documentation](https://docs.dynatrace.com/docs)
- [XGBoost documentation](https://xgboost.readthedocs.io/)
