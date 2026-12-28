"""Retrieve evidence from the saved historical supplier study."""
import csv
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / "documentation/product-match-results.csv"
STOP = {"and","the","for","with","are","this","what","show","risk","stock","supplier","study"}
LINKS = {
    "Suzuki Access recall": ("https://www.siam.in/siam-voluntary-recall",
        "https://www.fiemindustries.com/uploads/template-docs/f5cc1aff-46b5-4eab-9c68-f097ec0403b9.pdf#page=17"),
    "Bajaj magnet shortage update": (
        "https://www.bajajauto.com/-/media/images/bajajauto/media-kit/press-release/new-quarter-results/fy2025-26/bajaj-auto-earnings-call---q1-fy26.pdf",
        "https://www.endurancegroup.com/wp-content/uploads/2024/02/Concall-Transcript-07-02-2024.pdf#page=9"),
    "Yamaha brake recall": ("https://www.siam.in/siam-voluntary-recall",),
    "Royal Enfield reflector recall": ("https://royalenfield.com.au/recalls/reflectors/",),
    "Hero supply pause": ("https://www.heromotocorp.com/content/dam/hero-aem-website/in/investors/filing-reports/announcements-disclosures/other-notification/2025/Stockexchangeintimation16042025.pdf",),
    "Royal Enfield shutdown": ("https://stagecdn.eicher.in/content/dam/eicher-motors/investor/disclosures-under-regulation-46/disclosure-under-sub-regulation%288%29-of-regulation-30/Company%E2%80%99s%20Statement%20issued%20on%20May%2012%2C%202021.pdf",),
}


def retrieve(question):
    words = set(re.findall(r"[a-z0-9]+", question.lower())) - STOP
    if not words.intersection({"recall","shutdown","cuts","disruption","supplier","component","chetak","reflector","magnet","shortage","fascino","access","brake","pause","production","fiem","endurance","supplied"}):
        return []
    if "fiem" in words:
        words.add("fiemind")
    hits = []
    with DATA.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            identity = set(re.findall(r"[a-z0-9]+", (row["event"]+" "+row["symbol"]).lower()))
            details = set(re.findall(r"[a-z0-9]+", row["evidence"].lower()))
            score = 2 * len(words & identity) + len(words & details)
            if score:
                hits.append((score, row))
    hits.sort(key=lambda item: -item[0])
    return [row for score,row in hits[:3] if score == hits[0][0]]


def context(rows):
    passages = []
    for index,row in enumerate(rows, 1):
        passages.append(f"[{index}] {row['date']} {row['event']}, {row['symbol']}. "
            f"Product evidence: {row['evidence'] or 'unverified'}. "
            f"Historical customer mix {float(row['reported_share']):.2%}. "
            f"Sales-share model {float(row['baseline']):.2%}, product model {float(row['product']):.2%}. "
            f"Observed sector-relative return {100*float(row['excess']):+.2f} percentage points.")
    return "\n".join(passages)
