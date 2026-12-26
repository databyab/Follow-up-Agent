from tests.base import Agent
from unittest.mock import patch
import tempfile
from datetime import date
from fastapi.testclient import TestClient
from app.db import database, repository
from app.services import scheduler, workflow
from app.main import app
from app import config


class TestWorkflow(Agent):
    def test_import_and_silence(self):
        self.assertEqual(self.db.execute("select count(*),count(distinct customer) from invoice").fetchone()[:],(43,20))
        self.tick(2)
        self.assertEqual(len(self.sent),1)
        self.tick(1)
        self.tick(4)
        self.assertEqual(len(self.sent),3)
        self.tick(1)
        self.assertEqual(self.row()["state"],"No reply")
        with self.assertRaises(ValueError):
            self.act("Close")
        self.act("Close","Approved")
        self.assertEqual(self.row()["state"],"Closed")

    def test_other(self):
        self.reply("Noted")
        for days in [3,4,1]:
            self.tick(days)
        self.assertEqual(self.row()["state"],"No resolution")

    def test_dispute(self):
        self.reply(config.CASES[2].replace("103","101"))
        self.tick(9)
        self.assertEqual(len(self.sent),1)
        self.assertEqual(self.row()["state"],"Disputed")
        self.act("Resolved")
        self.tick()
        self.assertEqual(self.row()["cycle"],2)

    def test_confirm(self):
        self.reply("Paid")
        self.reply("Paid")
        self.assertEqual(self.row()["replies"],1)
        self.assertEqual(self.row()["state"],"Verification")
        self.act("Confirm full payment")
        workflow.receive(self.db,self.key,"<late>","noted")
        self.assertEqual(self.row()["state"],"Paid")

    def test_rejection(self):
        self.reply("Already paid")
        self.act("Not received")
        self.tick()
        self.assertEqual(len(self.sent),2)

    def test_date(self):
        self.reply("Payment kal tak ho jayega.")
        self.assertEqual(self.row()["promised"],"2026-12-26")
        self.assertEqual(self.row()["pledged"],75090)
        with patch.object(scheduler,"date_at",return_value=date(2026,12,27)):
            self.tick()
        self.assertEqual(self.row()["state"],"Overdue")

    def test_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder+"/test.db"
            db = database.connect(path)
            workflow.action(db,self.key,"Start",0)
            scheduler.tick(db,self.sent.append)
            db.close()
            db = database.connect(path)
            scheduler.tick(db,self.sent.append)
            self.assertEqual(len(self.sent),2)
            db.execute("update delivery set status='sending'")
            db.commit()
            db.close()
            db = database.connect(path)
            self.assertEqual(repository.get(db,self.key)["state"],"Review")
            db.close()

    def test_ui_api(self):
        with patch.object(database,"connect",return_value=self.db),TestClient(app) as client:
            self.assertEqual(len(client.get("/state").json()["rows"]),43)
            data = dict(id=self.key,action="Pause",version=self.row()["version"])
            for status in [200,409]:
                self.assertEqual(client.post("/action",json=data,headers={"x-local-ui":"1"}).status_code,status)

    def test_static_files_and_activity(self):
        with patch.object(database, "connect", return_value=self.db), TestClient(app) as client:
            home = client.get("/")
            for path in ["/static/app.js", "/static/styles.css"]:
                self.assertIn(path, home.text)
                self.assertEqual(client.get(path).status_code, 200)
            self.assertEqual(client.get("/activity").json(), client.get("/state").json()["events"])

    def test_demo_api_round_trip(self):
        with patch.object(database, "connect", return_value=self.db), TestClient(app) as client:
            for command, expected in [("Reply", "Verification"), ("Confirm full payment", "Paid")]:
                payload = dict(id=self.key, version=self.row()["version"], action=command, text="Paid.")
                result = client.post("/action", json=payload, headers={"X-Local-UI":"1"})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(self.row()["state"], expected)
