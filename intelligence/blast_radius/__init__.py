import networkx as nx
from dependency_graph import create_dependency_graph


def calculate_blast_radius(failed_service):

    graph = create_dependency_graph()

    if failed_service not in graph:
        return {
            "failed_service": failed_service,
            "affected_services": [],
            "impact_count": 0
        }

    affected = list(
        nx.ancestors(graph, failed_service)
    )

    return {
        "failed_service": failed_service,
        "affected_services": sorted(affected),
        "impact_count": len(affected)
    }