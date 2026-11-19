"""A bounded, dependency-free implementation of NSGA-II for valid route paths."""
from __future__ import annotations
import random
from .chromosome import random_path, crossover, mutate
from .objective_functions import evaluate_route, objectives
from .pareto_analysis import fast_non_dominated_sort, crowding_distance
from .route_validation import route_is_valid

DEFAULT_CONFIG = {"population_size": 40, "generations": 30, "crossover_probability": .85, "mutation_probability": .20, "max_route_length": 8, "random_seed": 42}

class NSGA2Optimizer:
    def __init__(self, graph, source, destination, config=None):
        self.graph, self.source, self.destination = graph, source, destination
        self.config = dict(DEFAULT_CONFIG); self.config.update(config or {})
        self._validate_config(); self.rng = random.Random(self.config["random_seed"])
        self.invalid_rejected = 0; self.repaired = 0

    def _validate_config(self):
        c = self.config
        if not (2 <= int(c["population_size"]) <= 150 and 1 <= int(c["generations"]) <= 150 and 2 <= int(c["max_route_length"]) <= 20):
            raise ValueError("Population, generation and maximum route-length limits are invalid.")
        if not (0 <= float(c["crossover_probability"]) <= 1 and 0 <= float(c["mutation_probability"]) <= 1):
            raise ValueError("Crossover and mutation probabilities must be between 0 and 1.")

    def _individual(self, route):
        value = evaluate_route(self.graph, route)
        if not value: return None
        return {"route": route, "evaluation": value, "objectives": objectives(value), "rank": None, "crowding_distance": 0.0}

    def _initial_population(self):
        pop = []
        attempts = self.config["population_size"] * 25
        while len(pop) < self.config["population_size"] and attempts:
            attempts -= 1
            route = random_path(self.graph, self.source, self.destination, self.rng, self.config["max_route_length"])
            if route and route_is_valid(self.graph, route, self.source, self.destination, self.config["max_route_length"]):
                item = self._individual(route)
                if item: pop.append(item)
            else: self.invalid_rejected += 1
        if not pop: raise ValueError("No valid connected route exists between the requested source and destination.")
        # A small network may have fewer unique paths than population size; repeats are legitimate GA individuals.
        return pop

    def _rank(self, pop):
        fronts = fast_non_dominated_sort(pop)
        for front in fronts: crowding_distance(front)
        return fronts

    def _tournament(self, pop):
        a, b = self.rng.choice(pop), self.rng.choice(pop)
        return a if (a["rank"], -a["crowding_distance"]) <= (b["rank"], -b["crowding_distance"]) else b

    def _next_population(self, combined):
        chosen = []
        for front in self._rank(combined):
            if len(chosen) + len(front) <= self.config["population_size"]: chosen.extend(front)
            else:
                front.sort(key=lambda x: x["crowding_distance"], reverse=True)
                chosen.extend(front[:self.config["population_size"] - len(chosen)])
                break
        return chosen

    def run(self):
        population = self._initial_population(); history = []
        for generation in range(self.config["generations"]):
            self._rank(population); children = []
            while len(children) < self.config["population_size"]:
                a, b = self._tournament(population), self._tournament(population)
                route = crossover(self.graph, a["route"], b["route"], self.source, self.destination, self.rng, self.config["max_route_length"]) if self.rng.random() < self.config["crossover_probability"] else list(a["route"])
                if self.rng.random() < self.config["mutation_probability"]:
                    changed = mutate(self.graph, route, self.source, self.destination, self.rng, self.config["max_route_length"])
                    self.repaired += int(changed != route); route = changed
                if route_is_valid(self.graph, route, self.source, self.destination, self.config["max_route_length"]):
                    item = self._individual(route)
                    if item: children.append(item)
                else: self.invalid_rejected += 1
            population = self._next_population(population + children)
            front = self._rank(population)[0]
            # The mean normalized scalar is a progress indicator, not model accuracy.
            mins, maxs = zip(*[(min(x["objectives"][i] for x in population), max(x["objectives"][i] for x in population)) for i in range(4)])
            scores = [sum((x["objectives"][i] - mins[i]) / (maxs[i] - mins[i]) if maxs[i] != mins[i] else 0 for i in range(4)) / 4 for x in population]
            history.append({"generation": generation + 1, "pareto_front_size": len(front), "best_normalized_objective_score": round(min(scores), 6), "average_normalized_objective_score": round(sum(scores) / len(scores), 6)})
        fronts = self._rank(population)
        # Unique route paths keep the human-facing Pareto set concise.
        pareto, seen = [], set()
        for item in fronts[0]:
            key = tuple(item["route"])
            if key not in seen: seen.add(key); pareto.append(item)
        return {"population": population, "pareto": pareto, "history": history, "invalid_rejected": self.invalid_rejected, "repaired": self.repaired}
