"""NSGA-II dominance, sorting and crowding calculations."""
import math

def dominates(a, b):
    return all(x <= y for x, y in zip(a["objectives"], b["objectives"])) and any(x < y for x, y in zip(a["objectives"], b["objectives"]))

def fast_non_dominated_sort(population):
    dominated, count, fronts = {}, {}, [[]]
    for p in population:
        key = id(p); dominated[key] = []; count[key] = 0
        for q in population:
            if dominates(p, q): dominated[key].append(q)
            elif dominates(q, p): count[key] += 1
        if count[key] == 0: p["rank"] = 0; fronts[0].append(p)
    i = 0
    while i < len(fronts) and fronts[i]:
        next_front = []
        for p in fronts[i]:
            for q in dominated[id(p)]:
                count[id(q)] -= 1
                if count[id(q)] == 0: q["rank"] = i + 1; next_front.append(q)
        if next_front: fronts.append(next_front)
        i += 1
    return fronts

def crowding_distance(front):
    if not front: return
    for item in front: item["crowding_distance"] = 0.0
    for objective in range(4):
        front.sort(key=lambda x: x["objectives"][objective])
        front[0]["crowding_distance"] = front[-1]["crowding_distance"] = math.inf
        low, high = front[0]["objectives"][objective], front[-1]["objectives"][objective]
        if high == low: continue
        for i in range(1, len(front) - 1):
            if not math.isinf(front[i]["crowding_distance"]):
                front[i]["crowding_distance"] += (front[i + 1]["objectives"][objective] - front[i - 1]["objectives"][objective]) / (high - low)
