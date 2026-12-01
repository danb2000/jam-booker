"""Alert channels. Every notifier has one method: notify(slots) -> None.

The scanner only knows this interface, so a channel can be swapped or added
without touching the scanning code.
"""

import os

from .base import ConsoleNotifier, Notifier, format_lines
from .whatsapp_cloud import WhatsAppCloudNotifier


def build_notifiers(env=None):
    env = os.environ if env is None else env
    notifiers = [ConsoleNotifier()]
    wa = WhatsAppCloudNotifier.from_env(env)
    if wa:
        notifiers.append(wa)
    return notifiers


__all__ = ["Notifier", "ConsoleNotifier", "WhatsAppCloudNotifier", "build_notifiers", "format_lines"]
