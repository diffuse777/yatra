"""Validation rules for route chromosomes."""

def route_is_valid(graph, route, source, destination, max_length=10):
    if not isinstance(route, list) or len(route) < 2 or len(route) > max_length:
        return False
    if route[0] != source or route[-1] != destination or len(set(route)) != len(route):
        return False
    return all(graph.get_edges(a, b) for a, b in zip(route, route[1:]))
