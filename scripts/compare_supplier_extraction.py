"""Compare the source-checked LLM with management-statement retrieval."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
private = json.loads((ROOT / ".local/supplier-statements-for-review.json").read_text(encoding="utf-8"))
evaluation = json.loads((ROOT / "documentation/supplier-extraction-eval.json").read_text())
results = []
for case in evaluation["cases"]:
    matches = [r for r in private if r["document"].split()[0] == case["supplier"]
               and case["vehicle"].lower() in r["statement"].lower()
               and case["part"].lower() in r["statement"].lower()]
    results.append({"supplier":case["supplier"],"vehicle":case["vehicle"],"part":case["part"],
                    "expected":case["expected"],"llm":case["supported"],"statement":bool(matches),
                    "source":matches[0]["page"] if matches else None})
report = {"evaluation":"Five development examples from two vehicles. Scores are in-sample.",
          "cases":results}
for method in ["llm","statement"]:
    report[method] = {"true_positives":sum(r[method] and r["expected"] for r in results),
                      "false_positives":sum(r[method] and not r["expected"] for r in results),
                      "false_negatives":sum(not r[method] and r["expected"] for r in results)}
(ROOT / "documentation/supplier-extraction-comparison.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(report["llm"], report["statement"])
