"""Generate reviewable supplier statements from the local issuer corpus."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.supplier_documents import INDEX

SUPPLY = re.compile(r"\bwe (?:are (?:already )?supplying|supply|have supplied|have started supplying)\b", re.I)
# Authors are verified separately for each covered transcript.
MANAGEMENT = {"Fiem investor call, November 2020": {"Rajesh Sharma","J.K. Jain"},
              "Endurance investor call, August 2021": {"Anurag Jain","Anurang Jain"}}
SPEAKER = re.compile(r"(?:^|\s)([A-Z][\w.\-]+(?: [A-Z][\w.\-]+){1,2}):\s*")


def extract(text, management):
    speakers = list(SPEAKER.finditer(text))
    for i, match in enumerate(speakers):
        if match[1] not in management:
            continue
        end = speakers[i+1].start() if i+1 < len(speakers) else len(text)
        for sentence in re.findall(r"[^.!?]+[.!?]", text[match.end():end]):
            if SUPPLY.search(sentence) and not sentence.endswith("?"):
                yield match[1], sentence.strip()


def run():
    found = {}
    for p in json.loads(INDEX.read_text(encoding="utf-8")):
        for speaker, quote in extract(p["text"], MANAGEMENT.get(p["title"],set())):
            key = (p["url"],speaker,quote)
            found[key] = {"document":p["title"],"page":p["url"],"speaker":speaker,"statement":quote}
    out = ROOT / ".local/supplier-statements-for-review.json"
    out.write_text(json.dumps(list(found.values()),indent=2,ensure_ascii=False),encoding="utf-8")
    print(f"{len(found)} management statements saved for review.")


if __name__ == "__main__":
    run()
