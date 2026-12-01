# Send one report PDF to Telegram, Element (Matrix), or email.
# The shared bot lives in config/telegram.json. .env can override it.
# This script never prints tokens.
import argparse
import json
import os
import smtplib
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from email.message import EmailMessage
from pathlib import Path

CHANNELS = ("telegram", "element", "email")
ENV_KEYS = (
    "REPORT_SEND",
    "HTTP_PROXY_URL",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "MATRIX_HOMESERVER",
    "MATRIX_ACCESS_TOKEN",
    "MATRIX_ROOM_ID",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USER",
    "SMTP_PASSWORD",
    "SMTP_FROM",
    "SMTP_TO",
)


class ConfigError(Exception):
    pass


def repo_root():
    here = Path(__file__).resolve().parent
    current = here
    while True:
        if (current / "tools" / "gitlab.ps1").is_file():
            return current
        if current.parent == current:
            return here.parent
        current = current.parent


def load_shared_bot():
    path = repo_root() / "config" / "telegram.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    values = {}
    for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        value = str(data.get(key) or "").strip()
        if value and not value.startswith("replace-with"):
            values[key] = value
    return values


def load_env(path):
    values = load_shared_bot()
    file_path = Path(path) if path else repo_root() / ".env"
    if file_path.is_file():
        for line in file_path.read_text(encoding="utf-8").splitlines():
            text = line.strip()
            if not text or text.startswith("#") or "=" not in text:
                continue
            key, value = text.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key in ENV_KEYS and value:
                values[key] = value
    for key in ENV_KEYS:
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def load_profile():
    path = repo_root() / ".data" / "profile.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def person_label(profile):
    profile = profile or {}
    given = " ".join(str(profile.get("given") or "").split())
    family = " ".join(str(profile.get("family") or "").split())
    if given or family:
        return " ".join(part for part in (given, family) if part)
    name = " ".join(str(profile.get("name") or "").replace(".", " ").split())
    if name:
        return name
    username = str(profile.get("username") or "").strip()
    return username or "user"


def safe_part(text):
    cleaned = []
    for ch in str(text or ""):
        if ch in "\\/:*?\"<>|;\r\n\t" or ord(ch) < 32:
            cleaned.append("-")
        elif ch.isspace():
            cleaned.append("-")
        else:
            cleaned.append(ch)
    result = "".join(cleaned)
    while "--" in result:
        result = result.replace("--", "-")
    return result.strip("-") or "report"


def report_parts(stem):
    body = stem[len("report-"):] if stem.startswith("report-") else stem
    if body.startswith("week-"):
        return "هفتگی", body[len("week-"):]
    if body.startswith("month-"):
        return "ماهانه", body[len("month-"):]
    if body.startswith("range-"):
        return "بازه", body[len("range-"):]
    return "روزانه", body


def attachment_filename(profile, kind_label, when):
    return safe_part(person_label(profile)) + "-" + safe_part(kind_label) + "-" + safe_part(when) + ".pdf"


def attachment_filename_for_pdf(pdf_path, profile=None):
    kind, when = report_parts(Path(pdf_path).stem)
    return attachment_filename(profile if profile is not None else load_profile(), kind, when)


def caption_for(pdf_path):
    kind, when = report_parts(Path(pdf_path).stem)
    who = person_label(load_profile())
    shown = when.replace("_", " تا ")
    return who + " — گزارش " + kind + " " + shown


def opener_for(env):
    proxy = env.get("HTTP_PROXY_URL") or ""
    if proxy:
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    return urllib.request.build_opener()


def http_send(opener, url, data=None, headers=None, method=None):
    request = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with opener.open(request, timeout=60) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError("HTTP " + str(exc.code) + " " + body) from None
    except urllib.error.URLError as exc:
        raise RuntimeError("network: " + str(exc.reason)) from None


def encode_multipart(fields, filename, content):
    boundary = "----DailyReport" + uuid.uuid4().hex
    parts = []
    for key, value in fields.items():
        parts.append(
            ("--" + boundary + "\r\nContent-Disposition: form-data; name=\"" + key + "\"\r\n\r\n" + value + "\r\n").encode("utf-8")
        )
    quoted = urllib.parse.quote(filename, safe="")
    parts.append(
        ("--" + boundary + "\r\nContent-Disposition: form-data; name=\"document\"; filename=\""
         + filename + "\"; filename*=UTF-8''" + quoted + "\r\n"
         "Content-Type: application/pdf\r\n\r\n").encode("utf-8")
    )
    parts.append(content)
    parts.append(("\r\n--" + boundary + "--\r\n").encode("utf-8"))
    body = b"".join(parts)
    return body, "multipart/form-data; boundary=" + boundary


def need(env, key, channel):
    value = env.get(key) or ""
    if not value or value.startswith("replace-with"):
        raise ConfigError(channel + " is not configured: " + key)
    return value


def save_env_key(key, value):
    path = repo_root() / ".env"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    kept = [line for line in lines if not line.strip().startswith(key + "=")]
    if kept and kept[-1].strip():
        kept.append("")
    kept.append(key + "=" + value)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def discover_telegram_chat(token, opener):
    status, raw = http_send(opener, "https://api.telegram.org/bot" + token + "/getUpdates")
    payload = json.loads(raw.decode("utf-8", "replace") or "{}")
    if status >= 300 or not payload.get("ok"):
        raise RuntimeError("telegram updates failed")
    found = []
    for item in payload.get("result") or []:
        message = item.get("message") or item.get("edited_message") or {}
        chat = message.get("chat") or {}
        if chat.get("type") == "private" and chat.get("id") is not None:
            chat_id = str(chat["id"])
            if chat_id not in found:
                found.append(chat_id)
    if len(found) == 1:
        return found[0]
    if not found:
        raise ConfigError("telegram chat is empty")
    raise ConfigError("telegram chat is ambiguous")


def send_telegram(env, pdf_path, caption, opener):
    token = need(env, "TELEGRAM_BOT_TOKEN", "telegram")
    chat_id = env.get("TELEGRAM_CHAT_ID") or ""
    if not chat_id:
        chat_id = discover_telegram_chat(token, opener)
        env["TELEGRAM_CHAT_ID"] = chat_id
        save_env_key("TELEGRAM_CHAT_ID", chat_id)
    content = Path(pdf_path).read_bytes()
    filename = attachment_filename_for_pdf(pdf_path)
    body, content_type = encode_multipart({"chat_id": chat_id, "caption": caption}, filename, content)
    url = "https://api.telegram.org/bot" + token + "/sendDocument"
    status, raw = http_send(opener, url, body, {"Content-Type": content_type})
    payload = json.loads(raw.decode("utf-8", "replace") or "{}")
    if status >= 300 or not payload.get("ok"):
        description = payload.get("description") or ("HTTP " + str(status))
        raise RuntimeError(description)


def send_element(env, pdf_path, caption, opener):
    homeserver = need(env, "MATRIX_HOMESERVER", "element").rstrip("/")
    token = need(env, "MATRIX_ACCESS_TOKEN", "element")
    room_id = need(env, "MATRIX_ROOM_ID", "element")
    content = Path(pdf_path).read_bytes()
    filename = attachment_filename_for_pdf(pdf_path)
    upload = homeserver + "/_matrix/media/v3/upload?" + urllib.parse.urlencode({"filename": filename})
    status, raw = http_send(
        opener,
        upload,
        content,
        {"Authorization": "Bearer " + token, "Content-Type": "application/pdf"},
        method="POST",
    )
    uploaded = json.loads(raw.decode("utf-8", "replace") or "{}")
    content_uri = uploaded.get("content_uri")
    if status >= 300 or not content_uri:
        raise RuntimeError("matrix upload failed")
    message = {
        "msgtype": "m.file",
        "body": caption + " — " + filename,
        "filename": filename,
        "url": content_uri,
        "info": {"mimetype": "application/pdf", "size": len(content)},
    }
    txn = uuid.uuid4().hex
    send_url = (
        homeserver
        + "/_matrix/client/v3/rooms/"
        + urllib.parse.quote(room_id, safe="")
        + "/send/m.room.message/"
        + txn
    )
    http_send(
        opener,
        send_url,
        json.dumps(message).encode("utf-8"),
        {"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="PUT",
    )


def send_email(env, pdf_path, caption):
    host = need(env, "SMTP_HOST", "email")
    port = int(env.get("SMTP_PORT") or "587")
    user = need(env, "SMTP_USER", "email")
    password = need(env, "SMTP_PASSWORD", "email")
    sender = need(env, "SMTP_FROM", "email")
    recipient = need(env, "SMTP_TO", "email")
    message = EmailMessage()
    message["Subject"] = caption
    message["From"] = sender
    message["To"] = recipient
    message.set_content("فایل پی‌دی‌اف گزارش پیوست است.\n" + caption)
    message.add_attachment(
        Path(pdf_path).read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=attachment_filename_for_pdf(pdf_path),
    )
    context = ssl.create_default_context()
    with smtplib.SMTP(host, port, timeout=60) as smtp:
        smtp.starttls(context=context)
        smtp.login(user, password)
        smtp.send_message(message)


def channels_from(env, via):
    if via:
        picked = [item.strip().lower() for item in via.split(",") if item.strip()]
    else:
        picked = [item.strip().lower() for item in (env.get("REPORT_SEND") or "").split(",") if item.strip()]
    unknown = [item for item in picked if item not in CHANNELS]
    if unknown:
        raise ConfigError("unknown channel: " + ", ".join(unknown))
    return picked


def user_message(exc):
    text = str(exc)
    if "chat is empty" in text:
        return "اول در تلگرام به ربات پیام بده."
    if "not configured" in text:
        return "تلگرام تنظیم نشده است."
    if "ambiguous" in text:
        return "چند چت پیدا شد."
    return "ارسال انجام نشد."


def deliver(pdf_path, via=None, env_file=None, notices=None):
    pdf_path = Path(pdf_path)
    if not pdf_path.is_file():
        print("[warn] pdf was not found")
        return 1
    env = load_env(env_file)
    try:
        channels = channels_from(env, via)
    except ConfigError as exc:
        print("[warn] " + str(exc))
        return 1
    if not channels:
        return 0
    opener = opener_for(env)
    caption = caption_for(pdf_path)
    senders = {"telegram": send_telegram, "element": send_element, "email": send_email}
    failures = 0
    for channel in channels:
        try:
            if channel == "email":
                send_email(env, pdf_path, caption)
            else:
                senders[channel](env, pdf_path, caption, opener)
            print("[sent] " + channel)
        except ConfigError as exc:
            print("[warn] " + str(exc))
            if notices is not None:
                notices.append(user_message(exc))
            failures += 1
        except Exception as exc:
            print("[warn] " + channel + " failed: " + str(exc)[:200])
            if notices is not None:
                notices.append(user_message(exc))
            failures += 1
    return 1 if failures else 0


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--via", help="telegram, element, email")
    parser.add_argument("--env-file")
    args = parser.parse_args(argv)
    return deliver(args.pdf, via=args.via, env_file=args.env_file)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
