from email.message import EmailMessage
from email.utils import make_msgid

from app.config import DAY, MODE, STEPS
from app.db import repository as repo
from app.db.repository import change, date_at, log, now


def tick(db, send):
    t = now(db)
    for row in repo.promised(db):
        if row["promised"] < str(date_at(t)):
            change(db,row["id"],"Overdue","Promise expired without confirmation · "+row["promised"])
    for row in repo.due(db, t):
        key, n = row["id"], row["step"]
        if n == len(STEPS):
            change(db,key,"No resolution" if row["replies"] else "No reply","Final response window ended")
            continue
        data = dict(contact_name=row["contact"], invoice_no=key, amount_inr=row["amount"],due_date=row["due"])
        mail = EmailMessage()
        mail["Subject"] = STEPS[n]["subject"].format(**data)
        body = STEPS[n]["body"].format(**data)
        mail.set_content(body)
        mid = make_msgid(domain="followup.local")
        mail["Message-ID"] = mid
        repo.reserve(db, mid, key, row["cycle"], n, mail["Subject"], body)
        try:
            send(mail)
        except Exception as exc:
            repo.delivery_status(db, mid, "uncertain")
            change(db,key,"Review","Check Sent before retry · "+type(exc).__name__)
        else:
            repo.delivery_status(db, mid, "sent")
            last = n+1 == len(STEPS)
            when = now(db)+DAY if last else max(row["started"]+STEPS[n+1]["day"]*DAY, now(db)+DAY)
            repo.schedule(db, key, when)
            log(db,key,f"{MODE} · {mail['Subject']} · playbook step {n+1} due\n{body}")
        db.commit()
