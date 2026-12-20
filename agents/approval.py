"""Approval agent: sends preview to Telegram and waits for Approve/Reject."""
import json, os, time
import requests
from .common import need


def _api(method, **kw):
    r = requests.post(f"https://api.telegram.org/bot{need('TELEGRAM_BOT_TOKEN')}/{method}", timeout=120, **kw)
    r.raise_for_status()
    return r.json()["result"]


def request_approval(video_path, caption, timeout_min=None):
    """Returns 'approved', 'rejected' or 'timeout'."""
    timeout_min = timeout_min or int(os.environ.get("APPROVAL_TIMEOUT_MIN", 120))
    chat = need("TELEGRAM_CHAT_ID")
    # drop old updates so we only react to this run's button press
    old = _api("getUpdates", data={"offset": -1})
    offset = old[-1]["update_id"] + 1 if old else 0
    kb = {"inline_keyboard": [[{"text": "✅ Approve & upload", "callback_data": "approve"},
                               {"text": "❌ Reject", "callback_data": "reject"}]]}
    with open(video_path, "rb") as f:
        _api("sendVideo", data={"chat_id": chat, "caption": caption[:1000],
                                "reply_markup": json.dumps(kb), "supports_streaming": "true"},
             files={"video": f})
    deadline = time.time() + timeout_min * 60
    while time.time() < deadline:
        ups = _api("getUpdates", data={"offset": offset, "timeout": 25, "allowed_updates": json.dumps(["callback_query"])})
        for u in ups:
            offset = u["update_id"] + 1
            cq = u.get("callback_query")
            if cq and str(cq["message"]["chat"]["id"]) == str(chat):
                _api("answerCallbackQuery", data={"callback_query_id": cq["id"], "text": "Got it"})
                return "approved" if cq["data"] == "approve" else "rejected"
    return "timeout"


def notify(text):
    _api("sendMessage", data={"chat_id": need("TELEGRAM_CHAT_ID"), "text": text})
