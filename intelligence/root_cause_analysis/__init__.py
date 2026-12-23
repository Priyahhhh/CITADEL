
from monitoring.prometheus_client import get_service_health
from dependency_graph import create_dependency_graph


def analyze_root_cause():
    services = get_service_health()
    graph = create_dependency_graph()

    failed_services = [
        item["service"]
        for item in services
        if item["status"] == "DOWN"
    ]

    if not failed_services:
        return {
            "status": "HEALTHY",
            "failed_services": [],
            "possible_root_causes": []
        }

    root_causes = []

    for service in failed_services:
        dependencies = list(graph.successors(service))

        failed_dependencies = [
            dependency
            for dependency in dependencies
            if dependency in failed_services
        ]

        if not failed_dependencies:
            root_causes.append(service)

    return {
        "status": "FAILURE_DETECTED",
        "failed_services": failed_services,
        "possible_root_causes": root_causes
    }
