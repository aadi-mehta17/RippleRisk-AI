"""Single-machine saved lists. Market refreshes do not drop these tables."""
from uuid import uuid4
import json


def ensure_lists(db):
    db.execute("CREATE TABLE IF NOT EXISTS watchlists(id TEXT PRIMARY KEY, body TEXT NOT NULL)")


def records(db,table):
    if table not in ("watchlists","portfolios"):
        raise ValueError("Invalid collection")
    return [dict(id=row["id"],**json.loads(row["body"])) for row in
            db.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def save_list(db,name,ids,key=None):
    ids=list(dict.fromkeys(ids))
    if not 1<=len(ids)<=200 or not name.strip() or len(name)>80:
        raise ValueError("Provide a name and 1–200 equities")
    marks=",".join("?" for _ in ids)
    count=db.execute(f"SELECT COUNT(*) FROM stocks WHERE eligible=1 AND id IN ({marks})",ids).fetchone()[0]
    if count!=len(ids):
        raise ValueError("Unsupported security")
    body=dict(name=name.strip(),ids=ids)
    with db:
        if key is None:
            key=uuid4().hex
            db.execute("INSERT INTO watchlists VALUES (?,?)",(key,json.dumps(body)))
        elif not db.execute("UPDATE watchlists SET body=? WHERE id=?",(json.dumps(body),key)).rowcount:
            raise KeyError(key)
    return dict(id=key,**body)
