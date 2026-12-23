
import networkx as nx


def create_dependency_graph():
    graph = nx.DiGraph()

    graph.add_edges_from([
        ("api-gateway", "user-service"),
        ("api-gateway", "product-service"),
        ("api-gateway", "order-service"),
        ("api-gateway", "payment-service"),
        ("order-service", "user-service"),
        ("order-service", "product-service"),
        ("payment-service", "order-service")
    ])

    return graph


def get_dependencies(service):
    graph = create_dependency_graph()

    if service not in graph:
        return []

    return list(graph.successors(service))


def get_dependents(service):
    graph = create_dependency_graph()

    if service not in graph:
        return []

    return list(graph.predecessors(service))
