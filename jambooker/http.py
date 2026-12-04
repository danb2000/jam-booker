import json
import time
import urllib.parse
import urllib.request

from .config import SETTINGS


class Http:
    """Tiny polite HTTP client: fixed delay between requests, one UA, timeouts."""

    def __init__(self, politeness=None):
        self.p = politeness or SETTINGS.politeness
        self._last = 0.0

    def _wait(self):
        gap = time.monotonic() - self._last
        if gap < self.p.delay_between_requests_s:
            time.sleep(self.p.delay_between_requests_s - gap)
        self._last = time.monotonic()

    def _open(self, req):
        self._wait()
        req.add_header("User-Agent", self.p.user_agent)
        req.add_header("Accept-Language", "he-IL,he;q=0.9,en;q=0.8")
        with urllib.request.urlopen(req, timeout=self.p.timeout_s) as r:
            return r.read().decode("utf-8", errors="replace")

    def get_text(self, url, params=None):
        if params:
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        return self._open(urllib.request.Request(url))

    def get_json(self, url, params=None):
        return json.loads(self.get_text(url, params))

    def post_form_json(self, url, form):
        data = urllib.parse.urlencode(form).encode()
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        req.add_header("X-Requested-With", "XMLHttpRequest")
        return json.loads(self._open(req))

    def post_json(self, url, body):
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        return json.loads(self._open(req))
