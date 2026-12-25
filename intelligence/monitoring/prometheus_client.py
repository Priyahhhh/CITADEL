import requests

PROMETHEUS_URL = "http://127.0.0.1:9090"


def get_service_health():
    url = f"{PROMETHEUS_URL}/api/v1/query"

    params = {"query": "up"}

    try:
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()

        data = response.json()

        if data["status"] != "success":
            return []

        services = []

        for item in data["data"]["result"]:
            services.append({
                "service": item["metric"]["job"],
                "instance": item["metric"]["instance"],
                "status": "UP" if float(item["value"][1]) == 1 else "DOWN"
            })

        return services

    except requests.RequestException as error:
        print("Prometheus connection error:", error)
        return []
