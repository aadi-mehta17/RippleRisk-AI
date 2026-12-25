"""Fictional customer-to-supplier exposure demo."""
import argparse

NETWORK = {
    "Auto": {"Components": 0.6, "Steel": 0.2},
    "Components": {"Steel": 0.5},
    "Steel": {"Mining": 0.4},
}
HOLDINGS = dict.fromkeys(["Auto", "Components", "Steel", "Mining", "Retail"], 100_000)


def exposure(graph, source, shock):
    if not 0 <= shock <= 1:
        raise ValueError("Shock must be between 0 and 1")
    best = {}

    def visit(path, score):
        company = path[-1]
        if score <= best.get(company, (0, ()))[0]:
            return
        best[company] = score, path
        for supplier, share in graph.get(company, {}).items():
            if not 0 <= share <= 1:
                raise ValueError("Invalid sales share")
            if supplier not in path:
                visit(path + (supplier,), score * share)

    visit((source,), shock)
    return best


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shock", type=float, default=40, help="Production cut in percent")
    args = parser.parse_args()
    if not 0 <= args.shock <= 100:
        parser.error("Enter a percentage between 0 and 100")
    results = exposure(NETWORK, "Auto", args.shock / 100)
    print("Fictional scenario | Exposure scores, not returns or probabilities")
    for name in HOLDINGS:
        value, route = results.get(name, (0, ()))
        print(f"{name:12} {value:6.1%}  {' -> '.join(route) or 'No active path'}")
    connected = sum(amount for name, amount in HOLDINGS.items() if name in results)
    print(f"Capital on active paths including source: INR {connected:,} / {sum(HOLDINGS.values()):,}")
