"""Path chromosome operators that retain simple, connected routes."""
from .route_validation import route_is_valid

def random_path(graph, source, destination, rng, max_length):
    def walk(node, path):
        if node == destination:
            return path
        if len(path) >= max_length:
            return None
        edges = list(graph.adjacency.get(node, [])); rng.shuffle(edges)
        for edge in edges:
            if edge["destination"] not in path:
                found = walk(edge["destination"], path + [edge["destination"]])
                if found: return found
        return None
    return walk(source, [source])

def crossover(graph, left, right, source, destination, rng, max_length):
    common = list(set(left[1:-1]).intersection(right[1:-1]))
    if not common: return list(left)
    point = rng.choice(common)
    child = left[:left.index(point) + 1] + right[right.index(point) + 1:]
    return child if route_is_valid(graph, child, source, destination, max_length) else list(left)

def mutate(graph, route, source, destination, rng, max_length):
    if len(route) <= 2: return list(route)
    pivot = rng.randrange(1, len(route))
    prefix = route[:pivot]
    tail = random_path(graph, prefix[-1], destination, rng, max_length - len(prefix) + 1)
    candidate = prefix + tail[1:] if tail else list(route)
    return candidate if route_is_valid(graph, candidate, source, destination, max_length) else list(route)
