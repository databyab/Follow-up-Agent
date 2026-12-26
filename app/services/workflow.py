import re
from app.db.repository import change, date_at, get, log, now, remember, store_reply
from app.llm import classifier

ACTIONS = {
    "Ready": ["Start"], "Verification": ["Confirm full payment", "Not received"],
    "Disputed": ["Resolved", "Close"], "Overdue": ["Resume", "Close"],
    "No reply": ["Resume", "Close"], "No resolution": ["Resume", "Close"],
    "Review": ["Resume", "Close", "Verify payment", "Record dispute"],
    "Promised": ["Verify payment"], "Chasing": ["Pause"]
}


def action(db, key, name, version, note=""):
    row = get(db, key)
    if row["version"] != version or name not in ACTIONS.get(row["state"], []):
        raise ValueError("Invoice changed. Refresh and check its current status.")
    reason = "Operator · "+name+" "+note.strip()
    if name == "Close" and not note.strip():
        raise ValueError("Add a closure note")
    target = {"Confirm full payment": "Paid", "Close": "Closed", "Pause": "Review",
              "Verify payment": "Verification", "Record dispute": "Disputed"}.get(name)
    if target:
        change(db, key, target, reason)
    else:
        t = now(db)
        change(db, key, "Chasing", reason, cycle=row["cycle"]+1, step=0, started=t,
               next=t, replies=0, promised=None, pledged=None)


def receive(db, key, mid, text, received=None, conflict=False):
    if not remember(db, mid, key, text):
        return
    row = get(db, key)
    log(db, key, "Reply · "+text)
    store_reply(db, key, text)
    if row["state"] in ("Paid","Closed","Ready"):
        log(db, key, "No automatic reopening")
        return
    ids = set(re.findall(r"\bINV-\d+\b", text.upper()))
    if conflict or ids-{key} or not text.strip() or len(text)>6000:
        change(db,key,"Review","Check thread, invoice reference or unreadable message")
        return
    obs = classifier.interpret(text, received or date_at(now(db)), row["amount"])
    why = classifier.ENGINE+" · "+obs.reason
    if obs.intent == "other":
        log(db,key,"No schedule change · "+why)
    elif row["state"] in ("Disputed","Review","Verification") and obs.intent != "review":
        change(db,key,"Review","Additional reply during review · "+why)
    elif obs.intent == "promise":
        amount = obs.amount or row["amount"]
        source = "explicit" if obs.amount else "assumed full balance"
        change(db,key,"Promised",f"{why} · {obs.day} · INR {amount} ({source})",
               promised=obs.day, pledged=amount)
    else:
        change(db,key,{"claim":"Verification","dispute":"Disputed","review":"Review"}[obs.intent],why)
