"""Development cases, not a held-out benchmark. Run with ENGINE=rules for zero API calls."""
import re
from datetime import date
from pathlib import Path

import json
from app import config
from app.db import database, repository
from app.llm import classifier

GOLD = Path(__file__).with_name("golden_dataset.json")
EXPECTED = [row["intent"] for row in json.loads(GOLD.read_text(encoding="utf-8"))]



def run():
    db = database.connect(":memory:")
    references = re.findall(r"^\d+\. .*?(INV-\d+)",(config.ROOT / "data/sample_replies.md").read_text(encoding="utf-8"),re.M)
    assert len(config.CASES)==len(EXPECTED)==len(references)==41
    correct = 0
    for i,(text,expected,key) in enumerate(zip(config.CASES,EXPECTED,references),1):
        # Use the fixture solely to obtain the balance, never to predict the target.
        obs = classifier.interpret(text,date(2026,12,25),repository.get(db,key)["amount"])
        passed = obs.intent==expected and not obs.reason.startswith("Extraction failed")
        correct += passed
        print(i,expected,obs.intent,"OK" if passed else "CHECK "+obs.reason)
    db.close()
    print(classifier.ENGINE, correct,"/ 41 matched the chosen routing policy")
    return correct


if __name__=="__main__":
    run()
