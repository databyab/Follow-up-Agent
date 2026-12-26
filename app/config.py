import os
import re
import json
from datetime import timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")
ENGINE = os.getenv("ENGINE", "rules")
if ENGINE not in {"rules","gemini","groq"}:
    raise ValueError("Choose rules, gemini or groq")
MODE = os.getenv("MODE", "demo")
if MODE not in ("demo", "live"):
    raise ValueError("Choose demo or live")
DAY = int(os.getenv("DAY_SECONDS", "60"))
if DAY < 10:
    raise ValueError("DAY_SECONDS must be at least 10")
IST = timezone(timedelta(hours=5, minutes=30))
STEPS = json.loads(Path(ROOT, "data/playbook.json").read_text(encoding="utf-8"))["steps"]
CASES = re.findall(r"^ +> (.+)$", Path(ROOT, "data/sample_replies.md").read_text(encoding="utf-8"), re.M)
USER = os.getenv("MAIL_USER","").strip().lower()
DEST = os.getenv("TEST_RECIPIENT","").strip().lower()
PASSWORD = os.getenv("MAIL_PASSWORD","")


def validate():
    if USER == DEST or not PASSWORD or not all(re.fullmatch(r"[\w.+-]+@[\w.-]+\.\w+",x) for x in (USER,DEST)):
        raise ValueError("Set two distinct test addresses and MAIL_PASSWORD")
