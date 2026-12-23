import subprocess
import time
import json
import os

from monitoring.prometheus_client import get_service_health

PROJECT_PATH = r"C:\Citadel"

HISTORY_FILE = os.path.join(
    os.path.dirname(__file__),
    "recovery_history.json"
)

ALLOWED_SERVICES = {
    "user-service",
    "product-service",
    "order-service",
    "payment-service",
    "api-gateway"
}

COOLDOWN_SECONDS = 60
MAX_ATTEMPTS = 3


def load_recovery_history():
    if not os.path.exists(HISTORY_FILE):
        return {}

    try:
        with open(HISTORY_FILE, "r") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid recovery history format")

        return data

    except (json.JSONDecodeError, OSError, ValueError) as error:
        raise RuntimeError(
            f"Recovery history could not be loaded safely: {error}"
        )


recovery_history = load_recovery_history()

last_recovery_time = {}

for service, attempts in recovery_history.items():
    if attempts:
        last_recovery_time[service] = max(
            item["time"] for item in attempts
        )


def save_recovery_history():
    temp_file = HISTORY_FILE + ".tmp"

    with open(temp_file, "w") as file:
        json.dump(recovery_history, file, indent=4)

    os.replace(temp_file, HISTORY_FILE)


def recover_service(service, execute=False):

    if service not in ALLOWED_SERVICES:
        return {
            "status": "REJECTED",
            "message": "Service is not in the allowed list"
        }

    if not execute:
        return {
            "status": "SIMULATION",
            "service": service,
            "message": "Recovery prepared. No container restarted."
        }

    current_time = time.time()
    attempts = recovery_history.get(service, [])

    if len(attempts) >= MAX_ATTEMPTS:
        return {
            "status": "MANUAL_INTERVENTION",
            "service": service,
            "message": "Maximum recovery attempts reached"
        }

    last_time = last_recovery_time.get(service, 0)

    if current_time - last_time < COOLDOWN_SECONDS:
        return {
            "status": "COOLDOWN",
            "service": service,
            "message": "Please wait before another recovery attempt"
        }

    last_recovery_time[service] = current_time

    try:
        result = subprocess.run(
            ["docker", "compose", "restart", service],
            cwd=PROJECT_PATH,
            capture_output=True,
            text=True,
            timeout=60
        )

        attempts.append({
            "time": current_time,
            "status": "SUCCESS" if result.returncode == 0 else "FAILED"
        })

        recovery_history[service] = attempts
        save_recovery_history()

        if result.returncode != 0:
            return {
                "status": "RECOVERY_FAILED",
                "service": service,
                "message": result.stderr.strip()
            }

        deadline = time.time() + 30

        while time.time() < deadline:
            services = get_service_health()

            status = next(
                (
                    item["status"]
                    for item in services
                    if item["service"] == service
                ),
                "UNKNOWN"
            )

            if status == "UP":
                return {
                    "status": "RECOVERY_VERIFIED",
                    "service": service,
                    "message": "Service restarted and health verified"
                }

            time.sleep(3)

        return {
            "status": "RECOVERY_UNVERIFIED",
            "service": service,
            "message": "Service did not become healthy within 30 seconds"
        }

    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as error:

        attempts.append({
            "time": current_time,
            "status": "FAILED"
        })

        recovery_history[service] = attempts
        save_recovery_history()

        return {
            "status": "RECOVERY_FAILED",
            "service": service,
            "message": str(error)
        }