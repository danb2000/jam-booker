"""WhatsApp via Meta's official WhatsApp Business Cloud API.

Sends one approved *template* message to each band member. Business-initiated
messages outside a 24h conversation window must use a pre-approved template,
so the template (default name "jam_slot_alert", language "he") needs one body
variable, for example:

    נפתח חדר חזרות: {{1}}. מי שיכול, שיזמין מהר!

Template variables may not contain newlines, so slots are joined with " | ".

Nothing is sent unless ALL of these environment variables are set
(as GitHub Actions secrets, never in the repo):
    WA_ENABLED=1
    WA_TOKEN             permanent access token (System User)
    WA_PHONE_NUMBER_ID   id of the sending number in Meta
    WA_RECIPIENTS        comma-separated numbers in international format, no "+"
Optional: WA_TEMPLATE (default jam_slot_alert), WA_LANG (default he).
"""

import json
import urllib.request

from .base import format_lines

GRAPH = "https://graph.facebook.com/v21.0"
MAX_PARAM = 900


class WhatsAppCloudNotifier:
    name = "whatsapp"

    def __init__(self, token, phone_number_id, recipients, template="jam_slot_alert", lang="he"):
        self.token = token
        self.phone_number_id = phone_number_id
        self.recipients = recipients
        self.template = template
        self.lang = lang

    @classmethod
    def from_env(cls, env):
        if env.get("WA_ENABLED") != "1":
            return None
        token = env.get("WA_TOKEN")
        pid = env.get("WA_PHONE_NUMBER_ID")
        recips = [r.strip().lstrip("+") for r in env.get("WA_RECIPIENTS", "").split(",") if r.strip()]
        if not (token and pid and recips):
            print("WhatsApp: WA_ENABLED=1 but WA_TOKEN / WA_PHONE_NUMBER_ID / WA_RECIPIENTS missing; skipping.")
            return None
        return cls(token, pid, recips, env.get("WA_TEMPLATE") or "jam_slot_alert", env.get("WA_LANG") or "he")

    def build_payload(self, to, slots):
        text = " | ".join(format_lines(slots))
        if len(text) > MAX_PARAM:
            text = text[: MAX_PARAM - 3] + "..."
        return {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": self.template,
                "language": {"code": self.lang},
                "components": [{"type": "body", "parameters": [{"type": "text", "text": text}]}],
            },
        }

    def notify(self, slots):
        errors = []
        for to in self.recipients:
            req = urllib.request.Request(
                f"{GRAPH}/{self.phone_number_id}/messages",
                data=json.dumps(self.build_payload(to, slots)).encode(),
                method="POST",
            )
            req.add_header("Authorization", f"Bearer {self.token}")
            req.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    r.read()
            except Exception as e:  # keep going so the other members still get it
                errors.append(f"...{to[-3:]}: {e}")
        print(f"WhatsApp: sent to {len(self.recipients) - len(errors)}/{len(self.recipients)}")
        if errors:
            raise RuntimeError("WhatsApp send failed for " + "; ".join(errors))
