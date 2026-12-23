import json
import os
import threading
import uuid
from datetime import datetime, timezone

from recovery_engine import ALLOWED_SERVICES, recover_service
from monitoring.prometheus_client import get_service_health
from blast_radius import calculate_blast_radius
from decision_engine import make_recovery_decision

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "approval_history.json")
lock = threading.Lock()

def now():
    return datetime.now(timezone.utc).isoformat()

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Invalid approval history format")
        return data
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Approval history cannot be loaded safely: {error}")

history = load_history()

def save_history():
    temp = HISTORY_FILE + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)
    os.replace(temp, HISTORY_FILE)

def get_requests():
    with lock:
        return list(reversed(history))

def create_request(service):
    if service not in ALLOWED_SERVICES:
        return {"status": "REJECTED", "message": "Service is not allowed"}

    health = get_service_health()
    item = next((x for x in health if x.get("service") == service), None)

    if not item or item.get("status") != "DOWN":
        return {
            "status": "REJECTED",
            "message": "A recovery request can only be created for a service currently reported DOWN."
        }

    impact = calculate_blast_radius(service)
    decision = make_recovery_decision(service, impact["impact_count"])

    with lock:
        existing = next(
            (x for x in history if x["service"] == service and x["status"] == "PENDING"),
            None
        )
        if existing:
            return {"status": "EXISTING_REQUEST", "request": existing}

        request = {
            "request_id": str(uuid.uuid4()),
            "service": service,
            "status": "PENDING",
            "created_at": now(),
            "decision": decision["decision"],
            "reason": decision["reason"],
            "impact_count": impact["impact_count"],
            "affected_services": impact["affected_services"],
            "execution_enabled": False,
            "execution_mode": "DRY_RUN_ONLY",
            "result": None
        }
        history.append(request)
        save_history()
        return {"status": "CREATED", "request": request}

def approve_request(request_id):
    with lock:
        request = next(
            (x for x in history if x["request_id"] == request_id),
            None
        )
        if not request:
            return {"status": "NOT_FOUND", "message": "Approval request not found"}

        if request["status"] != "PENDING":
            return {
                "status": "REJECTED",
                "message": f"Request is already {request['status']}."
            }

        service = request["service"]
        health = get_service_health()
        item = next((x for x in health if x.get("service") == service), None)

        if not item or item.get("status") != "DOWN":
            request["status"] = "STALE"
            request["updated_at"] = now()
            request["result"] = {
                "status": "SKIPPED",
                "message": "Service is no longer reported DOWN. No recovery action was attempted."
            }
            save_history()
            return {"status": "STALE", "request": request}

        # Deliberately hard-coded: approval never enables Docker restarts.
        result = recover_service(service, execute=False)

        request["status"] = "APPROVED_DRY_RUN"
        request["approved_at"] = now()
        request["updated_at"] = now()
        request["execution_enabled"] = False
        request["execution_mode"] = "DRY_RUN_ONLY"
        request["result"] = result
        save_history()

        return {
            "status": "APPROVED_DRY_RUN",
            "execution_enabled": False,
            "message": "Approval recorded. No Docker container was restarted.",
            "request": request
        }

def reject_request(request_id):
    with lock:
        request = next(
            (x for x in history if x["request_id"] == request_id),
            None
        )
        if not request:
            return {"status": "NOT_FOUND", "message": "Approval request not found"}

        if request["status"] != "PENDING":
            return {
                "status": "REJECTED",
                "message": f"Request is already {request['status']}."
            }

        request["status"] = "REJECTED"
        request["updated_at"] = now()
        request["result"] = {
            "status": "REJECTED",
            "message": "Operator rejected the recovery request. No action was executed."
        }
        save_history()
        return {"status": "REJECTED", "request": request}

