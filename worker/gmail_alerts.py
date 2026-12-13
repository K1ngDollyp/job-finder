import email
import imaplib
import os
import re

JOB_LINK_RE = re.compile(r"https?://(?:www\.)?(?:linkedin\.com/jobs/view|indeed\.com/viewjob)[^\s\"'<>]+")


def extract_alert_links(raw_email_bytes: bytes) -> list[str]:
    """Extract job links from an alert email without scraping the target site."""
    msg = email.message_from_bytes(raw_email_bytes)
    links: list[str] = []
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html"):
            payload = part.get_payload(decode=True)
            if isinstance(payload, bytes):
                text = payload.decode("utf-8", errors="ignore")
                links.extend(JOB_LINK_RE.findall(text))
    return list(dict.fromkeys(links))


def fetch_gmail_alert_links(label: str = "JobAlerts") -> list[str]:
    """Fetch unread alert emails from Gmail IMAP using an app password."""
    user = os.getenv("GMAIL_IMAP_USER", "")
    password = os.getenv("GMAIL_APP_PASSWORD", "")
    if not user or not password:
        return []

    links: list[str] = []
    with imaplib.IMAP4_SSL("imap.gmail.com") as imap:
        imap.login(user, password)
        imap.select(label)
        _, msg_nums = imap.search(None, "UNSEEN")
        for num in msg_nums[0].split():
            _, data = imap.fetch(num, "(RFC822)")
            for item in data:
                if isinstance(item, tuple):
                    links.extend(extract_alert_links(item[1]))
    return list(dict.fromkeys(links))
