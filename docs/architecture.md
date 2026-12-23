# CITADEL – System Architecture

## Intelligent Self-Healing Microservices Platform

CITADEL monitors a distributed microservices environment, analyzes failures,
calculates service impact, simulates recovery decisions, and provides
operator-controlled recovery approval.

## 1. High-Level Architecture

```mermaid
flowchart TB
    U[Operator] --> UI[React Dashboard]

    UI --> API[Python FastAPI Intelligence Engine]

    subgraph MICROSERVICES["Microservices Layer"]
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

    US -. Metrics .-> PROM
    PS -. Metrics .-> PROM
    OS -. Metrics .-> PROM
    PAY -. Metrics .-> PROM
    GW -. Metrics .-> PROM

    PROM --> GRAF
    PROM --> API

    subgraph INTELLIGENCE["CITADEL Intelligence"]
        RCA[Root Cause Analysis]
        BR[Blast Radius Analysis]
        DT[Digital Twin]
        DE[Decision Engine]
        AUTO[Automation Engine]
        APPROVAL[Approval Engine]
        REC[Recovery Engine]
    end

    API --> RCA
    RCA --> BR
    BR --> DE
    DE --> DT
    API --> AUTO
    AUTO --> APPROVAL
    APPROVAL --> REC

    REC -. Dry Run Only .-> RESULT[Recovery Result]
    RESULT --> UI
    GRAF --> UI
