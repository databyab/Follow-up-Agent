import os
import smtplib
import ssl
from app import config


def send(mail):
    if config.MODE == "demo":
        return
    config.validate()
    mail["From"], mail["To"] = config.USER, config.DEST
    with smtplib.SMTP_SSL(os.getenv("SMTP_HOST","smtp.gmail.com"),465,
                          context=ssl.create_default_context(),timeout=12) as server:
        server.login(config.USER,config.PASSWORD)
        server.send_message(mail)
