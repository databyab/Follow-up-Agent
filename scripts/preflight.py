"""Check integration access without sending an email or modifying the database."""
import imaplib
import os
import smtplib
import ssl
import sys
from datetime import date

from app import config
from app.llm import classifier


def check():
    print("Mode",config.MODE,"· engine",classifier.ENGINE)
    sample = classifier.interpret("We will pay tomorrow.",date(2026,12,25),75090)
    print(sample.model_dump())
    if sample.intent != "promise" or sample.day != "2026-12-26":
        raise ValueError("Expected a promise for 26 December. Check model access and output.")
    if config.MODE=="demo" and not config.USER:
        print("Mailbox skipped. Configure both test inboxes to check mail access.")
        return
    config.validate()
    ctx = ssl.create_default_context()
    with imaplib.IMAP4_SSL(os.getenv("IMAP_HOST","imap.gmail.com"),993,ssl_context=ctx,timeout=12) as box:
        box.login(config.USER,config.PASSWORD)
        if box.select("INBOX",readonly=True)[0]!="OK":
            raise ValueError("Cannot select mailbox")
    print("IMAP login OK")
    with smtplib.SMTP_SSL(os.getenv("SMTP_HOST","smtp.gmail.com"),465,context=ctx,timeout=12) as server:
        server.login(config.USER,config.PASSWORD)
    print("SMTP login OK. No email sent.")


if __name__=="__main__":
    try:
        check()
    except Exception as exc:
        print("Check failed:",type(exc).__name__,str(exc) if isinstance(exc,ValueError) else "Check account settings.")
        sys.exit(1)
