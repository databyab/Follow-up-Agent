from tests.base import Agent
from unittest.mock import patch
import os
from email.message import EmailMessage
from app import config
from app.db import repository
from app.services import workflow
from app.email import receiver, sender
from app.llm import classifier


class TestEmail(Agent):
    def test_thread(self):
        workflow.action(self.db,"INV-102","Start",0)
        self.tick()
        msg = EmailMessage()
        msg["From"]="reply@example.org"
        msg["Message-ID"]="<reply@example.org>"
        msg["In-Reply-To"]=self.sent[1]["Message-ID"]
        msg.set_content("Noted\nOn Tuesday, Accounts wrote:\n> Already paid")
        with patch.object(config,"DEST","reply@example.org"):
            receiver.ingest(self.db,msg.as_bytes())
            receiver.ingest(self.db,msg.as_bytes())
        self.assertEqual(self.row()["replies"],0)
        self.assertEqual(repository.get(self.db,"INV-102")["reply"],"Noted")

    def test_conflict(self):
        self.reply("Paid for INV-102")
        self.assertEqual(self.row()["state"],"Review")

    def test_simulated_live_round_trip(self):
        from unittest.mock import MagicMock
        import json
        recipient = "test@example.org"
        smtp, imap = MagicMock(), MagicMock()
        imap.select.return_value = ("OK", [])
        imap.uid.side_effect = [("OK",[b"1"]), ("OK",[(None,b"")])]
        response = MagicMock()
        facts = dict(intent="promise", reason="Will pay tomorrow",day="2026-12-26",amount=0)
        response.raise_for_status.return_value.json.return_value = {
            "candidates":[{"content":{"parts":[{"text":json.dumps(facts)}]}}]}
        with (patch.object(config,"MODE","live"),
              patch.multiple(config, USER="agent@example.org", DEST=recipient, PASSWORD="test"),
              patch("smtplib.SMTP_SSL") as outgoing, patch("imaplib.IMAP4_SSL") as incoming,
              patch.object(classifier,"ENGINE","gemini"),
              patch.dict(os.environ,GEMINI_API_KEY="test"),patch("httpx.post",return_value=response)):
            outgoing.return_value.__enter__.return_value = smtp
            incoming.return_value.__enter__.return_value = imap
            sender.send(self.sent[0])
            message = smtp.send_message.call_args.args[0]
            self.assertEqual(message["To"], recipient)
            reply = EmailMessage()
            reply["From"] = recipient
            reply["Subject"] = "Re: "+message["Subject"]
            reply["Message-ID"] = "<reply@example.org>"
            reply["In-Reply-To"] = message["Message-ID"]
            reply.set_content("Will pay tomorrow")
            imap.uid.side_effect = [("OK",[b"1"]),("OK",[(None,reply.as_bytes())])]
            receiver.poll(self.db)
            self.assertEqual(self.row()["state"],"Promised")
            self.assertEqual(self.row()["pledged"],75090)
