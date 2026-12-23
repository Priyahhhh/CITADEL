# CITADEL
## Resilience Beyond Failure

An Intelligent Self-Healing Microservices Platform for monitoring,
failure analysis, blast-radius assessment, digital-twin simulation,
and controlled recovery workflows.

## Architecture

CITADEL consists of five Spring Boot microservices:

- API Gateway - Port 8080
- User Service - Port 8081
- Product Service - Port 8082
- Order Service - Port 8083
- Payment Service - Port 8084

Infrastructure:
- PostgreSQL
- Docker Compose
- Prometheus
- Grafana

Intelligence Engine:
- Python
- FastAPI
- NetworkX

Frontend:
- React
- Vite
- Recharts
- Lucide React

## Core Capabilities

1. Microservice health monitoring
2. Dependency graph analysis
3. Root cause analysis
4. Blast-radius calculation
5. Intelligent recovery decisions
6. Digital-twin failure simulation
7. Recovery execution safeguards
8. Continuous incident monitoring
9. Recovery approval workflow
10. Recovery audit history
11. Grafana monitoring and alerting

## Local URLs

- Dashboard: http://localhost:5173
- API Gateway: http://localhost:8080
- Intelligence API: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

## Running the Platform

Start Docker Desktop first.

Start the microservices:

    cd C:\Citadel
    docker compose up -d

Start the intelligence engine in a separate PowerShell window:

    cd C:\Citadel\intelligence
    python -m uvicorn main:app --host 0.0.0.0 --port 8000

Start the React dashboard in another PowerShell window:

    cd C:\Citadel\dashboard
    npm run dev -- --host 127.0.0.1

## Recovery Safety

The current recovery workflow uses dry-run execution.

- Operator approval is required.
- Actual Docker restarts are disabled.
- Recovery recommendations do not automatically restart containers.
- Approval records are maintained for audit purposes.

## Project Status

Local development platform implemented with monitoring,
intelligence analysis, simulation, and approval workflows.

This is a development prototype, not yet a production-certified
self-healing platform.

## Future Enhancements

- Kubernetes deployment
- Advanced anomaly detection
- Predictive failure analysis
- Distributed tracing
- Secure operator authentication
- Production-grade recovery orchestration

---
CITADEL | Resilience Beyond Failure
