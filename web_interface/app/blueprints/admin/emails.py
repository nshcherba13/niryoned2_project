from flask_mail import Message
from flask import current_app

from app.extensions import mail

def send_email(subject: str, recipients: list[str], body: str):

    msg = Message(
        subject=subject,
        recipients=recipients,
        body=body,
        sender=current_app.config["MAIL_USERNAME"]
    )

    mail.send(msg)