"""Run a fixed regulatory-form parser on development and fresh validation filings."""
import json
import sys
from pathlib import Path
from io import BytesIO

from pypdf import PdfReader
from collect_confirmed_disruptions import CACHE, ROOT, fetch
sys.path.insert(0,str(ROOT))
from src.recall_fields import component_manufacturers

validation = [
    ("honda20","https://static.nhtsa.gov/odi/rcl/2020/RCLRPT-20V314-4001.PDF","DENSO International America, Inc."),
    ("hyundai21","https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V161-4299.PDF","Mando"),
]
results=[]
for case,url,expected in validation:
    path=CACHE/f"{case}.json"
    if not path.exists():
        pages=[" ".join((p.extract_text() or "").split()) for p in PdfReader(BytesIO(fetch(url))).pages]
        path.write_text(json.dumps(pages),encoding="utf-8")
    matches=component_manufacturers(json.loads(path.read_text(encoding="utf-8")))
    results.append(dict(case=case,expected=expected,found=matches,source=url,
        exact=([name.casefold().rstrip(".") for _,name in matches]==[expected.casefold().rstrip(".")])))
(ROOT/"documentation/recall-field-validation.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
print(results)
