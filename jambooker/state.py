"""Remembers which slots were open on the previous run.

A slot is "new" if it is open now and was not open last time. If a slot gets
booked and later frees up again, it alerts again (that is a real new opening).
"""

import json
import os


def load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, open_keys):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"open": sorted(open_keys)}, f, ensure_ascii=False, indent=1)


def diff(previous, current_slots, failed_venues=()):
    """Return (new_slots, keys_to_save).

    previous: loaded state dict or None (first run).
    failed_venues: venues whose scan failed this run; their previous keys are
    carried over so a temporary error does not cause a duplicate alert later.
    """
    prev_keys = set((previous or {}).get("open", []))
    current = {s.key: s for s in current_slots}
    carried = {k for k in prev_keys if k.split("|", 1)[0] in failed_venues}
    keys_to_save = set(current) | carried
    if previous is None:
        return [], keys_to_save
    new = [s for k, s in current.items() if k not in prev_keys]
    return sorted(new), keys_to_save
