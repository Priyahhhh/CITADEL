import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from monitoring.prometheus_client import get_service_health
from root_cause_analysis import analyze_root_cause
from blast_radius import calculate_blast_radius
from decision_engine import make_recovery_decision

HISTORY_FILE = Path(__file__).parent / "automation_history.json"
SCAN_INTERVAL = 10

lock = threading.Lock()
stop_event = threading.Event()
monitor_thread = None

state = {
    "monitoring": False,
    "execution_enabled": False,
    "execution_mode": "APPROVAL_REQUIRED",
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
            return state.copy()

        analysis = analyze_root_cause()
        failed = [
            item["service"]
            for item in services
            if item.get("status") == "DOWN"
        ]

        recommendations = []
        roots = analysis.get("possible_root_causes", [])

        if failed:
            for service in roots:
                impact = calculate_blast_radius(service)
                decision = make_recovery_decision(
                    service,
                    impact["impact_count"],
                    failure_count=1
                )

                recommendations.append({
                    "service": service,
                    "affected_services": impact["affected_services"],
                    "impact_count": impact["impact_count"],
                    "decision": decision["decision"],
                    "reason": decision["reason"],
                    "execution_status": (
                        "APPROVAL_REQUIRED"
                        if decision["decision"] == "AUTO_RECOVERY"
                        else "MANUAL_INTERVENTION"
                    )
                })

        if not failed:
            system_status = "HEALTHY"
        else:
            system_status = "FAILURE_DETECTED"

        now = datetime.now(timezone.utc).isoformat()

        snapshot = {
            "timestamp": now,
            "system_status": system_status,
            "services": services,
            "failed_services": failed,
            "possible_root_causes": roots,
            "recovery_recommendations": recommendations,
            "execution_enabled": False
        }

        signature = json.dumps({
            "system_status": system_status,
            "failed_services": sorted(failed),
            "recommendations": recommendations
        }, sort_keys=True)

        with lock:
            previous_signature = state.get("signature")

            state.update(snapshot)
            state["last_scan"] = now
            state["total_scans"] += 1
            state["monitoring"] = True
            state["execution_mode"] = "APPROVAL_REQUIRED"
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
        return state.copy()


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

    return {"status": "STARTED", "interval_seconds": SCAN_INTERVAL}


def get_automation_state():
    with lock:
        result = state.copy()
        result.pop("signature", None)
        return result


def get_automation_history():
    with lock:
        return list(reversed(history[-100:]))


load_history()
