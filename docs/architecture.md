# CITADEL – System Architecture

## Intelligent Self-Healing Microservices Platform

CITADEL is a Kubernetes-based intelligent self-healing microservices
platform. It monitors distributed services, detects failures, identifies
possible root causes, calculates blast radius, makes recovery decisions,
and automatically recovers eligible services.

The platform combines Prometheus monitoring, Python-based intelligence,
Kubernetes recovery automation, and a React dashboard.

## 1. High-Level Architecture

```mermaid
flowchart TB
    U[Operator] --> UI[React Dashboard]
    UI --> API[FastAPI Intelligence Engine]

    subgraph MICROSERVICES["Kubernetes Microservices - citadel namespace"]
        GW[API Gateway]
        US[User Service]
        PS[Product Service]
        OS[Order Service]
        PAY[Payment Service]

        GW --> US
        GW --> PS
        GW --> OS
        GW --> PAY
        OS --> US
        OS --> PS
        PAY --> OS
    end

    subgraph DATABASES["Database Layer"]
        DB1[(User Database)]
        DB2[(Product Database)]
        DB3[(Order Database)]
        DB4[(Payment Database)]
    end

    US --> DB1
    PS --> DB2
    OS --> DB3
    PAY --> DB4

    subgraph MONITORING["Monitoring Layer"]
        PROM[Prometheus]
        GRAF[Grafana]
    end

    GW -. Metrics .-> PROM
    US -. Metrics .-> PROM
    PS -. Metrics .-> PROM
    OS -. Metrics .-> PROM
    PAY -. Metrics .-> PROM

    PROM --> GRAF
    PROM --> API

    subgraph INTELLIGENCE["CITADEL Intelligence Engine"]
        RCA[Root Cause Analysis]
        BR[Blast Radius Analysis]
        DE[Decision Engine]
        AUTO[Automation Engine]
        REC[Recovery Engine]
    end

    API --> AUTO
    AUTO --> RCA
    RCA --> BR
    BR --> DE
    DE --> REC
    REC -->|Kubernetes API| K8S[Kubernetes Deployments]
    K8S --> MICROSERVICES

    API --> UI
    GRAF --> UI
```

## 2. Core Components

### 2.1 Microservices Layer

CITADEL manages five microservices:

- API Gateway
- User Service
- Product Service
- Order Service
- Payment Service

Each service runs as a Kubernetes deployment in the `citadel` namespace.

### 2.2 Database Layer

Four separate PostgreSQL databases support the application:

- User Database
- Product Database
- Order Database
- Payment Database

Recovery automation targets application deployments, not database containers
or database volumes.

### 2.3 Monitoring Layer

Prometheus collects application health metrics from all five services.

Grafana provides monitoring dashboards and alert visualization.

The Python intelligence engine queries Prometheus to identify service
availability and monitor system health.

### 2.4 Intelligence Engine

The FastAPI-based intelligence engine contains:

- Monitoring Client: Retrieves service health from Prometheus.
- Root Cause Analysis: Identifies likely root failures.
- Dependency Graph: Represents service relationships.
- Blast Radius Analysis: Calculates affected downstream services.
- Decision Engine: Determines whether automatic recovery is permitted.
- Automation Engine: Continuously scans service health.
- Recovery Engine: Executes approved-by-policy Kubernetes recovery actions.

## 3. Automatic Failure Detection and Recovery

**Test Date:** 25 December 2026

### 3.1 Monitoring and Failure Detection

The automation engine periodically scans Prometheus service-health data.

When a service becomes unavailable, CITADEL:

1. Detects the failure.
2. Identifies the failed service.
3. Performs root-cause analysis.
4. Calculates the blast radius.
5. Evaluates the recovery decision.

### 3.2 Recovery Decision Policy

CITADEL uses impact-based recovery decisions.

- Low-impact eligible failures: AUTO_RECOVERY.
- High-impact failures: MANUAL_INTERVENTION.
- Unknown services: Recovery rejected.
- Services exceeding the failed-attempt limit: MANUAL_INTERVENTION.

The current recovery safety configuration includes:

- Automatic Kubernetes recovery enabled.
- Kubernetes namespace: `citadel`.
- Baseline replicas: 1 per application service.
- Maximum failed recovery attempts: 3.
- Recovery cooldown: 60 seconds.
- Only allowlisted application services can be recovered.
- Recovery is verified using Kubernetes rollout status.
- Prometheus is used for additional monitoring verification.

### 3.3 Kubernetes Recovery

The recovery engine interacts with Kubernetes deployments.

Depending on the deployment state:

- If replicas are zero, it scales the deployment back to its configured baseline.
- Otherwise, it initiates a Kubernetes rollout restart.
- It waits for deployment availability and updated replicas.
- It records the recovery outcome in recovery history.

A successful Kubernetes recovery is recorded separately from a
Prometheus monitoring warning.

### 3.4 Historical Approval-Mode Test

An earlier controlled test used product-service scaled to zero replicas.

Observed results:

- Failure detected.
- Root cause identified as product-service.
- Blast radius calculated as three affected services.
- Recovery decision: MANUAL_INTERVENTION.
- An approval request was created.
- Dry-run recovery was simulated.
- The deployment was manually restored to one replica.

This test demonstrated the earlier approval workflow. The current
implementation uses automatic recovery for eligible failures.

### 3.5 Automatic Recovery Test

A later controlled test used payment-service.

The deployment was scaled to zero replicas to simulate a failure.

Observed results:

- CITADEL detected payment-service as DOWN.
- Root cause was identified as payment-service.
- Blast radius was calculated.
- Recovery decision: AUTO_RECOVERY.
- The recovery engine executed Kubernetes recovery.
- Kubernetes deployment returned to 1/1 READY.
- Recovery history recorded SUCCESS_MONITORING_WARNING because
  Prometheus verification was unavailable during those attempts.

The Prometheus port-forward was subsequently restored.

### 3.6 Recovery History

Recovery outcomes are stored in:

`intelligence/recovery_engine/recovery_history.json`

The history records recovery timestamps and outcomes, including:

- SUCCESS
- SUCCESS_MONITORING_WARNING
- FAILED

Historical failed attempts are retained for auditing.

Successful recovery warnings do not count toward the failed-attempt limit.

### 3.7 Final System Verification

**Verification Date:** 25 December 2026

Final Kubernetes deployment results:

| Service | Kubernetes Status |
|---|---|
| API Gateway | 1/1 READY |
| User Service | 1/1 READY |
| Product Service | 1/1 READY |
| Order Service | 1/1 READY |
| Payment Service | 1/1 READY |

Final Prometheus target results:

| Service | Monitoring Status |
|---|---|
| API Gateway | UP |
| User Service | UP |
| Product Service | UP |
| Order Service | UP |
| Payment Service | UP |

Overall system status: HEALTHY.

### 3.8 Safety and Reliability

- Recovery is restricted to an explicit service allowlist.
- Recovery actions are limited by a maximum failed-attempt count.
- A cooldown prevents rapid repeated recovery actions.
- High-impact failures require manual intervention.
- Kubernetes rollout health is checked after recovery.
- Recovery history is maintained for auditing.
- Database containers and persistent data are not recovery targets.

## 4. Current Execution Mode

Execution enabled: true

Execution mode: AUTOMATIC_KUBERNETES_RECOVERY

Monitoring: Active

Recovery approval: Not required for eligible automatic recovery decisions.

High-impact recovery: MANUAL_INTERVENTION.

## 5. Conclusion

CITADEL demonstrates an intelligent self-healing microservices
architecture with continuous monitoring, root-cause analysis,
dependency-aware blast-radius calculation, impact-based decisions,
and automatic Kubernetes recovery.

The payment-service test demonstrated automatic Kubernetes recovery.
The final verification confirmed all five application deployments
healthy and all five Prometheus targets UP.

The platform maintains recovery safety limits and preserves manual
intervention for high-impact failures.
