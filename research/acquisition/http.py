"""Cached, rate-limited HTTP client used by every acquisition script.

Design goals
------------
* Never download unchanged data twice: every response is stored on disk (gzip) keyed by URL.
* Be polite: a minimum interval between network requests and bounded retries with backoff.
* Be auditable: each cached file stores the URL and retrieval timestamp next to the payload.

Cached responses live in ``data/raw/http`` and are excluded from version control because the
underlying sources do not permit bulk redistribution.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from research.common.config import RAW, load_config

CACHE_DIR = RAW / "http"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class CachedResponse:
    url: str
    retrieved_at: str
    status: int
    text: str
    from_cache: bool

    def json(self):
        return json.loads(self.text)


class CachedClient:
    def __init__(self, min_interval: float | None = None, user_agent: str | None = None):
        cfg = load_config()["acquisition"]
        self.min_interval = cfg["min_request_interval"] if min_interval is None else min_interval
        self.session = requests.Session()
        retry = Retry(
            total=5,
            backoff_factor=1.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
            respect_retry_after_header=True,
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.headers["User-Agent"] = user_agent or cfg["user_agent"]
        self._last_request = 0.0
        self.network_requests = 0
        self.cache_hits = 0

    @staticmethod
    def _path(url: str) -> Path:
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return CACHE_DIR / digest[:2] / f"{digest}.json.gz"

    def cached(self, url: str) -> CachedResponse | None:
        path = self._path(url)
        if not path.exists():
            return None
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            meta = json.load(fh)
        return CachedResponse(meta["url"], meta["retrieved_at"], meta["status"], meta["text"], True)

    def get(self, url: str, max_age_days: float | None = None, timeout: float = 60) -> CachedResponse:
        """Return the response for ``url``, using the disk cache when possible.

        ``max_age_days`` forces a refresh of cached responses older than the given age. It is used
        only for still-changing data (for example the current signing period); historical
        requests are cached indefinitely.
        """
        hit = self.cached(url)
        if hit is not None:
            if max_age_days is None:
                self.cache_hits += 1
                return hit
            age = datetime.now(timezone.utc) - datetime.fromisoformat(hit.retrieved_at)
            if age.total_seconds() < max_age_days * 86400:
                self.cache_hits += 1
                return hit

        wait = self.min_interval - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        resp = self.session.get(url, timeout=timeout)
        self._last_request = time.monotonic()
        self.network_requests += 1
        resp.raise_for_status()
        result = CachedResponse(
            url=url,
            retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            status=resp.status_code,
            text=resp.text,
            from_cache=False,
        )
        path = self._path(url)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            json.dump(
                {"url": url, "retrieved_at": result.retrieved_at, "status": result.status, "text": result.text},
                fh,
            )
        tmp.replace(path)
        return result


_client: CachedClient | None = None


def client() -> CachedClient:
    global _client
    if _client is None:
        _client = CachedClient()
    return _client
