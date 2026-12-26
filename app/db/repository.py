import time
from datetime import datetime
from app.config import IST


def now(db):
    return time.time()+db.execute("select offset from clock").fetchone()[0]


def date_at(t):
    return datetime.fromtimestamp(t, IST).date()


def get(db, key):
    row = db.execute("select * from invoice where id=?", (key,)).fetchone()
    if not row:
        raise ValueError("Unknown invoice")
    return row


def log(db, key, detail):
    db.execute("insert into events values(?,?,?)", (now(db), key, detail))


def change(db, key, state, reason, **fields):
    old = get(db, key)["state"]
    fields.update(state=state, reason=reason)
    fields.setdefault("next", None)
    clause = ",".join(k+"=?" for k in fields)
    db.execute(f"update invoice set {clause},version=version+1 where id=?", (*fields.values(), key))
    log(db, key, f"{old} → {state} · {reason}")



def invoices(db):
    return [dict(r) for r in db.execute("select * from invoice order by id")]


def activity(db):
    return [dict(r) for r in db.execute("select * from events order by rowid desc")]


def advance(db, seconds):
    db.execute("update clock set offset=offset+?", (seconds,))


def remember(db, mid, key, text):
    return db.execute("insert or ignore into incoming values(?,?,?)", (mid,key,text)).rowcount


def store_reply(db, key, text):
    db.execute("update invoice set reply=?,replies=replies+1,version=version+1 where id=?", (text,key))


def promised(db):
    return db.execute("select * from invoice where state='Promised'").fetchall()


def due(db, t):
    return db.execute("select * from invoice where state='Chasing' and next<=? order by next", (t,)).fetchall()


def reserve(db, mid, key, cycle, step, subject, body):
    db.execute("insert into delivery values(?,?,?,?,?,?,?)",
               (mid, key, cycle, step, subject, body, "sending"))
    db.commit()  # Reserve before SMTP. Never replay an uncertain delivery.


def delivery_status(db, mid, status):
    db.execute("update delivery set status=? where mid=?", (status, mid))


def schedule(db, key, when):
    db.execute("update invoice set step=step+1,next=?,version=version+1 where id=?", (when,key))


def lookup_thread(db, ref):
    return db.execute("select id,cycle from delivery where mid=?", (ref,)).fetchone()


def seen(db, mid):
    return db.execute("select 1 from incoming where mid=?", (mid,)).fetchone()


def scanned(db, ref):
    return db.execute("select 1 from scanned where ref=?", (ref,)).fetchone()


def mark_scanned(db, ref):
    db.execute("insert into scanned values(?)", (ref,))


def has_event(db, detail):
    return db.execute("select 1 from events where detail=?", (detail,)).fetchone()
