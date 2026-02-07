import threading
from flask import Flask

from .emails import send_email


def send_email_async(app: Flask, subject: str, recipients: list[str], body: str):
    def task():
        with app.app_context():
            send_email(subject, recipients, body)

    thread = threading.Thread(target=task)
    thread.daemon = True
    thread.start()