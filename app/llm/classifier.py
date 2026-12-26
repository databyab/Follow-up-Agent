"""One language boundary. Only validated observations leave this module."""
import re
from datetime import date, timedelta

import httpx
from app.config import ENGINE
from app.llm.schemas import Observation
from app.llm.providers import model


def rules(text, today):
    s = text.lower()
    def result(intent, day=""):
        return Observation(intent=intent, reason=text[:240], day=str(day))

    if re.search(r"disput|damag|credit note|does not match|holding payment|not on our books|short shipment|incorrect|wrong rate", s):
        return result("dispute")
    if re.search(r"\b(not paid|unpaid|haven't paid|not yet paid)\b", s):
        return result("review")
    if re.search(r"\b(paid|settled|payment (done|processed)|utr|have released)\b", s) and "will be paid" not in s:
        return result("claim")
    if re.search(r"out of office|automated response|more days|resend|forwarding", s):
        return result("other")
    if re.search(r"\b(pay|paying|payment|clear|cheque|will be paid)\b", s):
        if "tomorrow" in s or "kal tak" in s:
            return result("promise", today + timedelta(days=1))
        if m := re.search(r"\d{4}-\d\d-\d\d", s):
            return result("promise", m[0])
        if m := re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b(?:\s+(\d{4}))?", s):
            month = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(m[2])+1
            year = int(m[3]) if m[3] else today.year + (month < today.month - 6)
            return result("promise", date(year, month, int(m[1])))
        return result("review")
    return result("other")


def interpret(text, today, balance):
    s = text.lower()
    if re.search(r"unsubscribe|stop (email|contact|send)|new ap email|all three|other one|remaining|the rest|balance will|close the balance|partial|deducted tds", s):
        return Observation(intent="review", reason="Check recipient, scope or payment allocation manually")
    try:
        obs = rules(text, today) if ENGINE == "rules" else model(text, today, balance, ENGINE)
        if not obs.reason.strip() or len(obs.reason) > 1000:
            raise ValueError("reason")
        if obs.intent == "promise":
            obs.day = date.fromisoformat(obs.day).isoformat()
        if obs.intent in ("promise", "claim"):
            amounts = re.findall(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)", s)
            if obs.amount not in (0, balance) or any(float(a.replace(",", "")) != balance for a in amounts):
                return Observation(intent="review", reason="Amount differs from full balance")
        return obs
    except Exception as exc:
        status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else ""
        return Observation(intent="review", reason=f"Extraction failed ({type(exc).__name__} {status}). Inspect reply.")
