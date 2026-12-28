"""Evaluate retrieval on fixed, issuer-scoped questions without an LLM."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.supplier_documents import search_pages, status

CASES = [
    ("Endurance transcript on Chetak suspension braking casting", "#page=15"),
    ("Fiem transcript on Suzuki Access tail lamp winkers mirrors", "#page=17"),
    ("Lumax investor presentation customer concentration", "lumaxworld.in"),
    ("Endurance document: what hardware is delivered for Bajaj's electric scooter Chetak?", "#page=15"),
    ("Fiem filing: which lights and rear-view equipment are fitted to the Suzuki Access?", "#page=17"),
]


def evaluate():
    rows = []
    for question, expected in CASES:
        hits = search_pages(question, limit=4)
        rows.append({"question": question, "expected": expected,
                     "returned": [p["url"] for p in hits],
                     "hit_at_4": any(expected in p["url"] for p in hits),
                     "top_score": hits[0]["retrieval_score"] if hits else 0})
    result = {"retriever": status(), "evaluation_type": "development smoke questions; not held-out validation", "cases": rows,
              "hit_rate_at_4": sum(r["hit_at_4"] for r in rows) / len(rows)}
    target = ROOT / "documentation" / "rag-retrieval-evaluation.json"
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    evaluate()
