
from dependency_graph import create_dependency_graph
from blast_radius import calculate_blast_radius
from decision_engine import make_recovery_decision


def simulate_failure(service):
    graph = create_dependency_graph()

    if service not in graph:
        return {
            "status": "ERROR",
            "message": f"Unknown service: {service}"
        }

    impact = calculate_blast_radius(service)

    decision = make_recovery_decision(
        service,
        impact["impact_count"]
    )

    return {
        "simulation": "COMPLETED",
        "failed_service": service,
        "affected_services": impact["affected_services"],
        "impact_count": impact["impact_count"],
        "recovery_decision": decision["decision"],
        "reason": decision["reason"]
    }
