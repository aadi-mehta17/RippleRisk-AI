from streamlit.testing.v1 import AppTest
from time import perf_counter
from pathlib import Path
a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=60).run()
assert not a.exception
assert a.get("pills")
for page in ("Screener","Announcements","Saved lists","Portfolio test","Compare weights","Price history","Supplier map","Stock research","Model results","Stock directory"):
    start=perf_counter()
    a.get("pills")[0].set_value(page).run()
    print(page,round(perf_counter()-start,2),len(a.exception),[e.message for e in a.exception],flush=True)
    assert not a.exception, page

