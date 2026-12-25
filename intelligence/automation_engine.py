import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from monitoring.prometheus_client import get_service_health
from root_cause_analysis import analyze_root_cause
from blast_radius import calculate_blast_radius
from decision_engine import make_recovery_decision
from recovery_engine import recover_service, recovery_history

HISTORY_FILE = Path(__file__).parent / "automation_history.json"
SCAN_INTERVAL = 10
AUTOMATIC_RECOVERY_ENABLED = True

lock = threading.Lock()
stop_event = threading.Event()
monitor_thread = None
in_progress = set()

# Remember incidents whose Kubernetes recovery already succeeded.
recovered_incidents = {
    service
    for service, attempts in recovery_history.items()
    if attempts and attempts[-1].get("status") in {
        "SUCCESS",
        "SUCCESS_MONITORING_WARNING"
    }
}

state = {
    "monitoring": False,
    "execution_enabled": AUTOMATIC_RECOVERY_ENABLED,
    "execution_mode": "AUTOMATIC_KUBERNETES_RECOVERY",
    "last_scan": None,
    "system_status": "STARTING",
    "services": [],
    "failed_services": [],
    "possible_root_causes": [],
    "recovery_recommendations": [],
    "error": None,
    "total_scans": 0
}

history = []


def load_history():
    global history
    try:
        if HISTORY_FILE.exists():
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                history = data[-500:]
    except (OSError, json.JSONDecodeError):
        history = []


def save_history():
    temporary = HISTORY_FILE.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8"
    )
    temporary.replace(HISTORY_FILE)


def run_automation_scan():
    global history

    try:
        services = get_service_health()

        if not services:
            with lock:
                state["system_status"] = "UNKNOWN"
                state["error"] = "No service health data received from Prometheus."
                state["last_scan"] = datetime.now(timezone.utc).isoformat()
                state["total_scans"] += 1
            return get_automation_state()

        # Clear handled incidents after monitoring confirms recovery.
        healthy_services = {
            item["service"]
            for item in services
            if item.get("status") == "UP"
        }

        with lock:
            recovered_incidents.difference_update(healthy_services)

        analysis = analyze_root_cause()

        failed = [
            item["service"]
            for item in services
            if item.get("status") == "DOWN"
        ]

        roots = analysis.get("possible_root_causes", [])
        recommendations = []

        for service in roots:
            if service not in failed:
                continue

            # Do not restart a service repeatedly for the same incident.
            with lock:
                already_recovered = service in recovered_incidents

            if already_recovered:
                recommendations.append({
                    "service": service,
                    "decision": "RECOVERY_ALREADY_COMPLETED",
                    "reason": "Kubernetes recovery already succeeded. Waiting for monitoring connectivity to recover.",
                    "execution_status": "RECOVERY_COMPLETED_WAITING_FOR_MONITORING"
                })
                continue

            impact = calculate_blast_radius(service)

            # Only FAILED attempts count toward the failure limit.
            previous_attempts = sum(
                1 for item in recovery_history.get(service, [])
                if item.get("status") == "FAILED"
            )

            decision = make_recovery_decision(
                service,
                impact["impact_count"],
                failure_count=previous_attempts
            )

            recommendation = {
                "service": service,
                "affected_services": impact["affected_services"],
                "impact_count": impact["impact_count"],
                "decision": decision["decision"],
                "reason": decision["reason"],
                "execution_status": "NOT_EXECUTED"
            }

            if decision["decision"] == "AUTO_RECOVERY":
                with lock:
                    if service in in_progress:
                        recommendation["execution_status"] = "RECOVERY_IN_PROGRESS"
                        recommendations.append(recommendation)
                        continue

                    in_progress.add(service)

                try:
                    result = recover_service(service, execute=True)
                    recommendation["recovery_result"] = result
                    recovery_status = result.get("status", "UNKNOWN")
                    recommendation["execution_status"] = recovery_status

                    if recovery_status in {
                        "RECOVERY_VERIFIED",
                        "KUBERNETES_RECOVERED_MONITORING_UNAVAILABLE"
                    }:
                        with lock:
                            recovered_incidents.add(service)

                except Exception as exc:
                    recommendation["execution_status"] = "RECOVERY_ERROR"
                    recommendation["recovery_error"] = str(exc)

                finally:
                    with lock:
                        in_progress.discard(service)

            else:
                recommendation["execution_status"] = "MANUAL_INTERVENTION"

            recommendations.append(recommendation)

        updated_services = get_service_health()

        updated_failed = [
            item["service"]
            for item in updated_services
            if item.get("status") == "DOWN"
        ]

        # Clear incidents once monitoring confirms the service is UP.
        updated_healthy = {
            item["service"]
            for item in updated_services
            if item.get("status") == "UP"
        }

        with lock:
            recovered_incidents.difference_update(updated_healthy)

        updated_analysis = analyze_root_cause()
        updated_roots = updated_analysis.get("possible_root_causes", [])

        system_status = "HEALTHY" if not updated_failed else "FAILURE_DETECTED"
        now = datetime.now(timezone.utc).isoformat()

        snapshot = {
            "timestamp": now,
            "system_status": system_status,
            "services": updated_services,
            "failed_services": updated_failed,
            "possible_root_causes": updated_roots,
            "recovery_recommendations": recommendations,
            "execution_enabled": AUTOMATIC_RECOVERY_ENABLED,
            "execution_mode": "AUTOMATIC_KUBERNETES_RECOVERY"
        }

        signature = json.dumps(snapshot, sort_keys=True)

        with lock:
            previous_signature = state.get("signature")

            state.update(snapshot)
            state["last_scan"] = now
            state["total_scans"] += 1
            state["monitoring"] = True
            state["execution_enabled"] = AUTOMATIC_RECOVERY_ENABLED
            state["execution_mode"] = "AUTOMATIC_KUBERNETES_RECOVERY"
            state["error"] = None
            state["signature"] = signature

            if signature != previous_signature:
                history.append(snapshot)
                history = history[-500:]
                save_history()

        return snapshot

    except Exception as exc:
        with lock:
            state["system_status"] = "ERROR"
            state["error"] = str(exc)
            state["last_scan"] = datetime.now(timezone.utc).isoformat()
            state["total_scans"] += 1
        return get_automation_state()


def monitor_loop():
    while not stop_event.is_set():
        run_automation_scan()
        stop_event.wait(SCAN_INTERVAL)


def start_monitor():
    global monitor_thread

    with lock:
        if monitor_thread and monitor_thread.is_alive():
            return {"status": "ALREADY_RUNNING"}

        stop_event.clear()
        monitor_thread = threading.Thread(
            target=monitor_loop,
            name="citadel-automation-monitor",
            daemon=True
        )
        monitor_thread.start()

    return {
        "status": "STARTED",
        "interval_seconds": SCAN_INTERVAL,
        "execution_mode": "AUTOMATIC_KUBERNETES_RECOVERY"
    }


def get_automation_state():
    with lock:
        result = state.copy()
        result.pop("signature", None)
        return result


def get_automation_history():
    with lock:
        return list(reversed(history[-100:]))


load_history()
