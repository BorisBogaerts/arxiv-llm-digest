import email
import imaplib
import smtplib
from datetime import datetime, timedelta
from email.header import decode_header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import keyring
import markdown
import requests

from environment_vars import (
    EMAIL_ACCOUNT,
    EMAIL_PASSWORD,
    IMAP_SERVER,
)


def markdown_to_html(md: str) -> str:
    return markdown.markdown(md, extensions=["extra"])

class email_interface:
    ''' Interface for fetching and sending emails via IMAP and SMTP. '''
    def __init__(self):
        # Login
        self.IMAP_SERVER = IMAP_SERVER
        self.EMAIL_ACCOUNT = EMAIL_ACCOUNT
        self.APP_PASSWORD = EMAIL_PASSWORD

        self.mail = imaplib.IMAP4_SSL(self.IMAP_SERVER)
        if self.EMAIL_ACCOUNT is None or self.APP_PASSWORD is None:
            raise ValueError("Email account or app password not set in keyring.")
        self.mail.login(self.EMAIL_ACCOUNT, self.APP_PASSWORD)
        self.mail.select("inbox")

    def fetch_emails(self, from_address: str="no-reply@arxiv.org", n_hours_since_now: int=30) -> dict[str, str] | None:
        since_date = (datetime.now() - timedelta(hours=n_hours_since_now)).strftime("%d-%b-%Y")
        status, messages = self.mail.search(
            None,
            f'(FROM "{from_address}") SINCE "{since_date}"'
        )
        if status != "OK":
            return None
        email_ids = messages[0].split()
        emails = {}

        for eid in email_ids:
            status, msg_data = self.mail.fetch(eid, "(RFC822)")
            raw_email = msg_data[0][1] # ty: ignore

            msg = email.message_from_bytes(raw_email) # type: ignore

            subject, encoding = decode_header(msg["Subject"])[0]
            date = msg["Date"]
            time = datetime.strptime(date, "%a, %d %b %Y %H:%M:%S %z")
            if isinstance(subject, bytes):
                subject = subject.decode(encoding or "utf-8")

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        body += part.get_payload(decode=True).decode(errors="ignore")
            else:
                body = msg.get_payload(decode=True).decode(errors="ignore")
            emails[time.strftime("%d %m %Y")] = body
        return emails
    
    def send_email(self, subject: str, markdown_body: str, to: str|None=None):
        html_body: str = markdown_to_html(markdown_body)
        if self.EMAIL_ACCOUNT is None or self.APP_PASSWORD is None:
            raise ValueError("Email account or app password not set in keyring.")

        msg = MIMEMultipart("alternative")
        msg["From"] = self.EMAIL_ACCOUNT
        msg["To"] = self.EMAIL_ACCOUNT if to is None else to
        msg["Subject"] = subject

        # Plain text fallback
        msg.attach(MIMEText(markdown_body, "plain", "utf-8"))

        # HTML version
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(self.EMAIL_ACCOUNT, self.APP_PASSWORD)
            server.send_message(msg)

    def logout(self):
        self.mail.logout()

# WARNING: Used at some point, but currently not in the main pipeline
# needs to be updated when used again
def publish_to_teams(date: str, message: str) -> bool:
    webhook_url = keyring.get_password("teams", "webhook")
    payload = {
        "@type": "MessageCard",
        "@context": "https://schema.org/extensions",
        "summary": f"Paper Summary for {date}",
        "themeColor": "0076D7",
        "title": f"📄 Paper Summary {date}",
        "sections": [
            {
                "markdown": True,
                "text": message
            }
        ]
    }
    # payload = {
    #     "text": message
    # }
    resp = requests.post(webhook_url, json=payload)
    return resp.status_code == 200