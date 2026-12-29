"""Frozen Part 573 parser transfer check on five additional public filings."""
import io
import json
import sys
import hashlib
from unittest.mock import patch
from pathlib import Path
from urllib.request import Request, urlopen
from pypdf import PdfReader
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.recall_fields import component_manufacturers
from src.private_providers import ModelQuery, model_answer

CASES = [
    ("23V855", "2023/RCLRPT-23V855-3267.PDF", "Robert Bosch LLC."),
    ("23V360", "2023/RCLRPT-23V360-6160.PDF", "Robert Bosch GmbH (Blaichach Plant)"),
    ("24V697", "2024/RCLRPT-24V697-1149.PDF", "Continental Automotive Technologies GmbH"),
    ("24E092", "2024/RCLRPT-24E092-3813.PDF", "Continental Automotive Systems, Inc."),
    ("24V739", "2024/RCLRPT-24V739-1481.PDF", "Continental Automotive Technologies GmbH"),
    ("24V943", "2024/RCLRPT-24V943-9935.PDF", "Continental Automotive Systems, Inc."),
]

def main():
    cache = ROOT / ".local/fresh-filings"
    cache.mkdir(parents=True, exist_ok=True)
    results = []
    for key, suffix, expected in CASES:
        url = "https://static.nhtsa.gov/odi/rcl/" + suffix
        target = cache / (key + ".pdf")
        if not target.exists():
            with urlopen(Request(url, headers={"User-Agent": "RippleRisk research"}), timeout=30) as response:
                target.write_bytes(response.read())
        pages = [" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(target.read_bytes())).pages]
        found = component_manufacturers(pages)
        evidence = [{"title": f"NHTSA filing {key}", "url": url+f"#page={n}", "text": pages[n-1]} for n, _ in found]
        with patch("src.supplier_documents.search_pages", return_value=evidence):
            answer = model_answer("unused-for-structured-field", ModelQuery(question=f"What does filing {key} name in its component manufacturer field?", summary=""))
        results.append({"id": key, "source": url, "expected": expected, "found": found,
                        "answer_mode": "structured-field grounding, not free-form LLM evaluation", "answer": answer,
                        "answer_correct": expected in answer and url in answer,
                        "exact": any(name.casefold().rstrip('.') == expected.casefold().rstrip('.') for _, name in found)})
        (cache / (key + ".json")).write_text(json.dumps(pages), encoding="utf-8")
    report = {"protocol": "Original five-form transfer sample plus one new follow-up filing (24V943). Expected names fixed from primary sources before each run. Small convenience sample, not general accuracy.",
              "parser_sha256": hashlib.sha256((ROOT/'src/recall_fields.py').read_bytes()).hexdigest(),
              "cases": results, "exact_matches": sum(x["exact"] for x in results), "total": len(results)}
    (ROOT / "documentation/fresh-filing-evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
