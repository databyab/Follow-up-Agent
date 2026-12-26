import os
import unittest
from datetime import date

os.environ.update(MODE="demo", ENGINE="rules", DAY_SECONDS="60")

from app import config
from app.db import database, repository
from app.services import workflow, scheduler


class Agent(unittest.TestCase):
    def setUp(self):
        self.db = database.connect(":memory:")
        self.addCleanup(self.db.close)
        self.sent = []
        self.key = "INV-101"
        self.act("Start")
        self.tick()

    def act(self, name, note=""):
        workflow.action(self.db,self.key,name,self.row()["version"],note)

    def row(self):
        return repository.get(self.db,self.key)

    def tick(self, days=0):
        self.db.execute("update clock set offset=offset+?",(days*config.DAY,))
        scheduler.tick(self.db,self.sent.append)

    def reply(self,text):
        workflow.receive(self.db,self.key,"<reply>",text,date(2026,12,25))
