import subprocess
import time
import json
import os

from monitoring.prometheus_client import get_service_health

NAMESPACE = "citadel"

HISTORY_FILE = os.path.join(
    os.path.dirname(__file__),
    "recovery_history.json"
)

BASELINE_REPLICAS = {
    "user-service": 1,
    "product-service": 1,
    "order-service": 1,
    "payment-service": 1,
    "api-gateway": 1
}

ALLOWED_SERVICES = set(BASELINE_REPLICAS)

COOLDOWN_SECONDS = 60
MAX_ATTEMPTS = 3

def load_recovery_history():
    if not os.path.exists(HISTORY_FILE):
        return {}

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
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

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(recovery_history, file, indent=4)

    os.replace(temp_file, HISTORY_FILE)

def run_kubectl(args, timeout=15):
    return subprocess.run(
        ["kubectl"] + args,
        capture_output=True,
        text=True,
        timeout=timeout
    )

def get_deployment(service):
    result = run_kubectl([
        "get", "deployment", service,
        "-n", NAMESPACE,
        "-o", "json"
    ])

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    return json.loads(result.stdout)

def record_attempt(service, timestamp, status):
    attempts = recovery_history.setdefault(service, [])

    attempts.append({
        "time": timestamp,
        "status": status
    })

    last_recovery_time[service] = timestamp
    save_recovery_history()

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
            "namespace": NAMESPACE,
            "message": "No deployment restarted."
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

    try:
        deployment = get_deployment(service)

        desired = deployment.get("spec", {}).get("replicas", 1)
        baseline = BASELINE_REPLICAS[service]

        if desired == 0:
            action = run_kubectl([
                "scale",
                f"deployment/{service}",
                f"--replicas={baseline}",
                "-n", NAMESPACE
            ])
            action_message = "Restored deployment to baseline replicas."
        else:
            action = run_kubectl([
                "rollout",
                "restart",
                f"deployment/{service}",
                "-n", NAMESPACE
            ])
            action_message = "Deployment restart requested."

        if action.returncode != 0:
            record_attempt(service, current_time, "FAILED")
            return {
                "status": "RECOVERY_FAILED",
                "service": service,
                "message": action.stderr.strip()
            }

        deadline = time.time() + 120

        while time.time() < deadline:

            rollout = run_kubectl([
                "rollout", "status",
                f"deployment/{service}",
                "-n", NAMESPACE,
                "--timeout=5s"
            ], timeout=10)

            deployment = get_deployment(service)

            spec = deployment.get("spec", {})
            status = deployment.get("status", {})

            desired = spec.get("replicas", 0)
            available = status.get("availableReplicas", 0)
            updated = status.get("updatedReplicas", 0)

            kubernetes_healthy = (
                rollout.returncode == 0
                and desired >= baseline
                and available >= baseline
                and updated >= baseline
            )

            if kubernetes_healthy:
                health = get_service_health()

                item = next(
                    (
                        x for x in health
                        if x.get("service") == service
                    ),
                    None
                )

                if item and item.get("status") == "UP":
                    record_attempt(service, current_time, "SUCCESS")

                    return {
                        "status": "RECOVERY_VERIFIED",
                        "service": service,
                        "message": action_message +
                                   " Kubernetes and Prometheus health verified."
                    }

                record_attempt(
                    service,
                    current_time,
                    "SUCCESS_MONITORING_WARNING"
                )

                return {
                    "status": "KUBERNETES_RECOVERED_MONITORING_UNAVAILABLE",
                    "service": service,
                    "message": "Kubernetes deployment is healthy, but Prometheus could not verify the service. Check its port-forward and scrape target."
                }

            time.sleep(5)

        record_attempt(service, current_time, "FAILED")

        return {
            "status": "RECOVERY_FAILED",
            "service": service,
            "message": "Kubernetes deployment did not become ready within 120 seconds."
        }

    except (
        subprocess.TimeoutExpired,
        FileNotFoundError,
        OSError,
        RuntimeError,
        ValueError,
        KeyError
    ) as error:

        record_attempt(service, current_time, "FAILED")

        return {
            "status": "RECOVERY_FAILED",
            "service": service,
            "message": str(error)
        }
