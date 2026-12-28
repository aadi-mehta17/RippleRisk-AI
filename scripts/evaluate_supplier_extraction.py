"""Evaluate source-backed component extraction using the configured local Ollama."""
import json
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.private_providers import local_model
from src.supplier_documents import search_pages

# Questions and labels fixed before running extraction. Labels describe the retrieved sources.
CASES = [
    ("Fiem", "Suzuki Access", "tail lamp", True),
    ("Fiem", "Suzuki Access", "ignition coil", False),
    ("Fiem", "Suzuki Access", "mirrors", True),
    ("Endurance", "Bajaj Chetak", "suspension", False),
    ("Endurance", "Bajaj Chetak", "rare earth magnet", False),
]


def normalize(value):
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def run(cases=CASES, retriever=search_pages, output_path=ROOT / "documentation/supplier-extraction-eval.json"):
    model = local_model()
    if not model:
        raise SystemExit("Configure the existing local Ollama model before evaluating extraction.")
    results = []
    with requests.Session() as client:
        client.trust_env = False
        for supplier, vehicle, part, expected in cases:
            pages = retriever(f"{supplier} {vehicle} {part}")
            question = f"Does the supplier {supplier} explicitly state it supplies {part} for {vehicle}?"
            content = "\n".join(p["text"] for p in pages)
            reply = client.post("http://127.0.0.1:11434/api/chat", timeout=(3,90),
                json={"model":model,"stream":False,"format":"json",
                    "options":{"temperature":0,"seed":19,"num_ctx":4096,"num_predict":180},
                    "messages":[{"role":"system","content":"Check the provided issuer passages only. Require explicit management confirmation. Attribute analyst statements to the analyst; questions are insufficient evidence. Return JSON with supported (boolean) and quote (short exact contiguous source quotation proving this part is supplied for this vehicle). If evidence is missing return false and an empty quote. Do not infer from general product capabilities."},
                        {"role":"user","content":question+"\nPassages:\n"+content}]})
            reply.raise_for_status()
            obj = json.loads(reply.json()["message"]["content"])
            quote = normalize(str(obj.get("quote","")))
            source = next((p["url"] for p in pages if quote and quote in normalize(p["text"])), None)
            accepted = obj.get("supported") is True and bool(source) and normalize(part) in quote
            results.append(dict(supplier=supplier, vehicle=vehicle, part=part, expected=expected,
                model_support=obj.get("supported"), supported=accepted, citation=source if accepted else None,
                retrieved=[p["url"] for p in pages]))
    output = {"model":model,"correct":sum(r["supported"]==r["expected"] for r in results),
              "count":len(results),"cases":results}
    output_path.write_text(json.dumps(output,indent=2),encoding="utf-8")
    for row in results:
        print(row["vehicle"],row["part"],"accepted:",row["supported"],"expected:",row["expected"])


if __name__ == "__main__":
    run()
