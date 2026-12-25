#!/usr/bin/env python3
"""Send a MIS Simulation health alert email using SMTP settings from env or a file.

Configuration keys (environment or ``--env-file``):
  SMTP_HOST, SMTP_PORT (default 465), SMTP_USER, SMTP_PASS, SMTP_FROM,
  SMTP_STARTTLS (set 1 for port 587 STARTTLS), MIS_SIM_ALERT_EMAIL_TO.

Usage:
  python3 deploy/send_alert.py --to ops@example.edu --subject "..." --body "..."
"""

from __future__ import annotations

import argparse
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path

_RELEVANT_PREFIXES = ("SMTP_",)
_RELEVANT_KEYS = {"MIS_SIM_ALERT_EMAIL_TO", "ALERT_EMAIL_TO"}


def load_env_file(path: str) -> dict[str, str]:
    env: dict[str, str] = {}
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return env
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        env[key] = value
    return env


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--to", default="")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--body", required=True)
    parser.add_argument("--env-file", default="")
    args = parser.parse_args()

    env = load_env_file(args.env_file) if args.env_file else {}
    env.update({
        key: value for key, value in os.environ.items()
        if key in _RELEVANT_KEYS or key.startswith(_RELEVANT_PREFIXES)
    })
    host = env.get("SMTP_HOST", "").strip()
    recipient = (args.to or env.get("MIS_SIM_ALERT_EMAIL_TO") or env.get("ALERT_EMAIL_TO") or "").strip()
    if not host or not recipient:
        print("SMTP_HOST or alert recipient is not configured", file=sys.stderr)
        return 2
    port = int(env.get("SMTP_PORT", "587" if env.get("SMTP_STARTTLS") == "1" else "465"))
    user = env.get("SMTP_USER", "")
    password = env.get("SMTP_PASS", env.get("SMTP_PASSWORD", ""))
    sender = env.get("SMTP_FROM", user or "mis-sim@localhost")

    message = EmailMessage()
    message["Subject"] = args.subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(args.body)
    recipients = [item.strip() for item in recipient.split(",") if item.strip()]
    timeout = float(env.get("SMTP_TIMEOUT", "20"))

    try:
        if env.get("SMTP_STARTTLS") == "1":
            with smtplib.SMTP(host, port, timeout=timeout) as client:
                client.starttls(context=ssl.create_default_context())
                if user:
                    client.login(user, password)
                client.send_message(message, to_addrs=recipients)
        else:
            with smtplib.SMTP_SSL(host, port, timeout=timeout, context=ssl.create_default_context()) as client:
                if user:
                    client.login(user, password)
                client.send_message(message, to_addrs=recipients)
    except Exception as exc:  # noqa: BLE001 - report any delivery failure to the caller
        print(f"email alert failed: {exc}", file=sys.stderr)
        return 1
    print("email alert sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
