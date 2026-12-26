"""Dedicated test mailbox. A single controlled address simulates every customer."""
import email
import imaplib
import os
import ssl
from email import policy
from email.utils import parseaddr
from app import config
from app.db import repository as repo
from app.services.invoice_matcher import match
from app.email.parser import latest_reply


def ingest(db, raw):
    msg = email.message_from_bytes(raw, policy=policy.default)
    mid = str(msg.get("Message-ID","")).strip()
    if parseaddr(str(msg.get("From","")))[1].lower()!=config.DEST or not mid:
        return
    if repo.seen(db, mid):
        return
    text, day = latest_reply(msg, repo.date_at(repo.now(db)))
    match(db, msg, mid, text, day)


def poll(db):
    config.validate()
    with imaplib.IMAP4_SSL(os.getenv("IMAP_HOST","imap.gmail.com"),993,
                          ssl_context=ssl.create_default_context(),timeout=12) as box:
        box.login(config.USER,config.PASSWORD)
        if box.select("INBOX",readonly=True)[0]!="OK":
            raise RuntimeError("Inbox unavailable")
        uidvalidity = box.response("UIDVALIDITY")[1][0]
        status, data = box.uid("search",None,"FROM",'"'+config.DEST+'"')
        if status!="OK":
            raise RuntimeError("Mailbox search failed")
        for uid in data[0].split():
            ref = f"{uidvalidity}-{uid}"
            if repo.scanned(db, ref):
                continue
            status, content = box.uid("fetch",uid,"(BODY.PEEK[])")
            if status!="OK":
                raise RuntimeError("Fetch failed")
            ingest(db,content[0][1])
            repo.mark_scanned(db, ref)
            db.commit()
