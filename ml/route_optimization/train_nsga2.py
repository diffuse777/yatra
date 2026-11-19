"""CLI entry point for an explicit NSGA-II run using project transport data."""
import argparse, json
from .optimize_route import optimize_route

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("source"); parser.add_argument("destination"); parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(); print(json.dumps(optimize_route(args.source, args.destination, {"random_seed": args.seed}), indent=2))
if __name__ == "__main__": main()
