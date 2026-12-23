from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from monitoring.prometheus_client import get_service_health
from root_cause_analysis import analyze_root_cause
from blast_radius import calculate_blast_radius
from decision_engine import make_recovery_decision
from digital_twin import simulate_failure
from recovery_engine import recover_service, recovery_history, last_recovery_time, COOLDOWN_SECONDS, MAX_ATTEMPTS

app = FastAPI(
    title="CITADEL Intelligence Engine",
    description="Intelligent Self-Healing Microservices Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "project": "CITADEL",
        "status": "RUNNING",
        "message": "Intelligence Engine is online"
    }


@app.get("/health")
def system_health():
    return {
        "services": get_service_health()
    }


@app.get("/analyze")
def analyze():
    return analyze_root_cause()


@app.get("/blast-radius/{service}")
def blast_radius(service: str):
    return calculate_blast_radius(service)


@app.get("/decision/{service}")
def decision(service: str, impact_count: int = 0):
    return make_recovery_decision(service, impact_count)


@app.get("/simulate/{service}")
def simulate(service: str):
    return simulate_failure(service)


@app.post("/recover/{service}")
def recover(service: str):
    return recover_service(service, execute=False)

@app.get("/orchestrate")
def orchestrate():

    health = get_service_health()

    analysis = analyze_root_cause()

    if analysis["status"] == "HEALTHY":
        return {
            "system_status": "HEALTHY",
            "services": health,
            "message": "All services are running. No recovery required."
        }

    failed_services = analysis["failed_services"]

    results = []

    for service in failed_services:

        impact = calculate_blast_radius(service)

        decision = make_recovery_decision(
            service,
            impact["impact_count"]
        )

        recovery = recover_service(
            service,
            execute=False
        )

        results.append({
            "failed_service": service,
            "affected_services": impact["affected_services"],
            "impact_count": impact["impact_count"],
            "recovery_decision": decision["decision"],
            "reason": decision["reason"],
            "recovery": recovery["status"]
        })

    return {
        "system_status": "FAILURE_DETECTED",
        "possible_root_causes": analysis["possible_root_causes"],
        "recovery_results": results
    }

@app.get("/recovery-status")
def recovery_status():

    import time

    services = {}

    for service in [
        "user-service",
        "product-service",
        "order-service",
        "payment-service",
        "api-gateway"
    ]:

        attempts = recovery_history.get(service, [])
        last_time = last_recovery_time.get(service, 0)

        remaining_cooldown = max(
            0,
            int(COOLDOWN_SECONDS - (time.time() - last_time))
        )

        services[service] = {
            "attempt_count": len(attempts),
            "maximum_attempts": MAX_ATTEMPTS,
            "remaining_cooldown_seconds": remaining_cooldown,
            "history": attempts
        }

    return {
        "recovery_safety": "ACTIVE",
        "services": services
    }

@app.get("/recovery-history")
def get_recovery_history():

    from recovery_engine import recovery_history

    return {
        "total_services_tracked": len(recovery_history),
        "recovery_history": recovery_history
    }
@app.get("/metrics")
def get_metrics():
    import requests
    import time
    from datetime import datetime

    queries = {
        "cpu": "process_cpu_usage",
        "memory": 'sum by (job) (jvm_memory_used_bytes{area="heap"})',
        "requests": "sum by (job) (rate(http_server_requests_seconds_count[1m]))"
    }

    output = {}
    end = int(time.time())
    start = end - 3600

    for name, query in queries.items():
        try:
            response = requests.get(
                "http://localhost:9090/api/v1/query_range",
                params={
                    "query": query,
                    "start": start,
                    "end": end,
                    "step": 60
                },
                timeout=10
            )
            response.raise_for_status()
            results = response.json()["data"]["result"]

            points = {}

            for series in results:
                service = series["metric"].get("job", "unknown")
                for timestamp, value in series["values"]:
                    moment = datetime.fromtimestamp(
                        float(timestamp)
                    ).strftime("%H:%M")
                    if moment not in points:
                        points[moment] = {"time": moment}
                    try:
                        points[moment][service] = float(value)
                    except ValueError:
                        points[moment][service] = 0

            output[name] = list(points.values())

        except (requests.RequestException, KeyError, ValueError):
            output[name] = []

    return output


# CITADEL AUTOMATION MONITOR
from automation_engine import (
    start_monitor,
    get_automation_state,
    get_automation_history,
    run_automation_scan
)

@app.on_event("startup")
def start_citadel_automation():
    start_monitor()


@app.get("/automation/status")
def automation_status():
    return get_automation_state()


@app.get("/automation/history")
def automation_history():
    return {
        "count": len(get_automation_history()),
        "events": get_automation_history()
    }


@app.post("/automation/scan")
def automation_manual_scan():
    return run_automation_scan()

# CITADEL APPROVAL WORKFLOW
from fastapi import HTTPException
from approval_engine import (
    get_requests,
    create_request,
    approve_request,
    reject_request
)

@app.get("/approval/requests")
def approval_requests():
    return {
        "count": len(get_requests()),
        "requests": get_requests(),
        "execution_enabled": False,
        "execution_mode": "DRY_RUN_ONLY"
    }

@app.post("/approval/requests/{service}")
def create_recovery_approval(service: str):
    result = create_request(service)
    if result["status"] == "REJECTED":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@app.post("/approval/requests/{request_id}/approve")
def approve_recovery_request(request_id: str):
    result = approve_request(request_id)
    if result["status"] == "NOT_FOUND":
        raise HTTPException(status_code=404, detail=result["message"])
    return result

@app.post("/approval/requests/{request_id}/reject")
def reject_recovery_request(request_id: str):
    result = reject_request(request_id)
    if result["status"] == "NOT_FOUND":
        raise HTTPException(status_code=404, detail=result["message"])
    return result
