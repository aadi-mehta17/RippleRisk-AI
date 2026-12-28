"""Transfer the frozen supplier QA protocol to unseen regulatory documents."""
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from evaluate_supplier_extraction import ROOT, run
from extract_supplier_statements import extract, MANAGEMENT

files = {r["id"]:r for r in json.loads((ROOT/"data/confirmed_disruptions.json").read_text())}
# Matched unsupported role swaps. Fix the labels before running either method.
examples = [
    ("ford18","Autoliv","Ford","airbag module",True),
    ("ford18","Autoliv","Ford","injection-molding process",False),
    ("bmw17","ARC","BMW","inflators",True),
    ("bmw17","KSS","BMW","inflator manufacture",False),
    ("ford24","Magna","Ford Flex","rear analog camera",True),
    ("ford24","Autoliv","Ford Flex","rear analog camera",False),
    ("nissan18","Autoliv","Nissan","knee air bag module",True),
    ("nissan18","Magna","Nissan","knee air bag module",False),
]
cases = [row[1:] for row in examples]

def retrieve(question):
    key = next(key for key,s,v,p,_ in examples if f"{s} {v} {p}" == question)
    pages = json.loads((ROOT/f".local/confirmed-disruptions/{key}.json").read_text(encoding="utf-8"))
    chunks = []
    for n, page in enumerate(pages,1):
        words = page.split()
        for start in range(0,len(words),110):
            if len(words[start:start+145]) >= 18:
                chunks.append({"url":files[key]["url"]+f"#page={n}","text":" ".join(words[start:start+145])})
    tf = TfidfVectorizer(stop_words="english",sublinear_tf=True,ngram_range=(1,2))
    scores = (tf.fit_transform([r["text"] for r in chunks]) @ tf.transform([question]).T).toarray().ravel()
    found = []
    for i in scores.argsort()[::-1]:
        if scores[i] < .07 or len(found)==2: break
        if chunks[i]["url"] not in [r["url"] for r in found]: found.append(chunks[i])
    return found

if __name__ == "__main__":
    target = ROOT/"documentation/new-filing-extraction.json"
    run(cases, retrieve, target)
    result = json.loads(target.read_text())
    for test,(key,*_) in zip(result["cases"],examples):
        test["filing"]=key
        pages=retrieve(" ".join(test[k] for k in ("supplier","vehicle","part")))
        test["statement_rule"]=any(list(extract(p["text"],MANAGEMENT.get(key,set()))) for p in pages)
    target.write_text(json.dumps(result,indent=2),encoding="utf-8")
