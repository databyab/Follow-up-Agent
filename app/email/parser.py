import re
from email.utils import parsedate_to_datetime

from app.config import IST


def latest_reply(msg, fallback_date):
    part = msg.get_body(preferencelist=("plain",))
    text = part.get_content() if part else ""
    text = re.split(r"(?im)^(?:>.*|On .{1,500}wrote:\s*$|From:\s|--+Original Message--+)",text)[0].strip()
    try:
        day = parsedate_to_datetime(str(msg["Date"])).astimezone(IST).date()
    except (ValueError,TypeError,AttributeError):
        day = fallback_date
    return text, day
