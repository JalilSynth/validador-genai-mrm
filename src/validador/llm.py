"""OpenAI-compatible chat client with an audit trail.

Every call the validator makes is written to a JSONL record: the exact request
body, the raw answer, latency and token usage. The record serves three purposes:

- audit trail: a reviewer can see exactly what was sent and what came back;
- resumability: a long run on a CPU picks up where it stopped;
- replay: with VALIDADOR_REPLAY=1 the client answers from the record and never
  touches a server, so CI can rebuild every metric and the report for free.

Requests are keyed by a hash of the body, so a changed prompt is a new call.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import httpx


def body_key(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


class RecordedLLM:
    def __init__(self, record: Path, base_url: str | None = None, model: str | None = None,
                 replay: bool | None = None, timeout: float = 1800.0):
        self.record = Path(record)
        self.base_url = (base_url or os.getenv("VALIDADOR_LLM_URL", "http://localhost:8081/v1")).rstrip("/")
        self.model = model or os.getenv("VALIDADOR_LLM_MODEL", "qwen3-4b-instruct-2507-q4_k_m")
        self.replay = os.getenv("VALIDADOR_REPLAY") == "1" if replay is None else replay
        self.timeout = timeout
        self.cache: dict[str, dict] = {}
        if self.record.exists():
            for line in self.record.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.cache[r["key"]] = r

    def find(self, **tag) -> dict | None:
        """The recorded call whose tag matches (used in replay, where retrieval may differ)."""
        for r in self.cache.values():
            if all(r["tag"].get(k) == v for k, v in tag.items()):
                return r
        return None

    def chat(self, body: dict, tag: dict | None = None) -> dict:
        body = {"model": self.model, **body}
        key = body_key(body)
        if key in self.cache:
            return self.cache[key]
        if self.replay:
            raise KeyError(f"replay mode: no recorded answer for request {key} ({tag})")
        t0 = time.time()
        for attempt in range(30):  # a local server answers 503 while it loads
            try:
                resp = httpx.post(f"{self.base_url}/chat/completions", json=body, timeout=self.timeout)
                if resp.status_code != 503:
                    break
            except httpx.ConnectError:
                if attempt == 29:
                    raise
            time.sleep(10)
            t0 = time.time()
        resp.raise_for_status()
        data = resp.json()
        rec = {"key": key, "tag": tag or {}, "request": body,
               "text": data["choices"][0]["message"].get("content") or "",
               "finish_reason": data["choices"][0].get("finish_reason"),
               "usage": data.get("usage", {}), "served_model": data.get("model"),
               "seconds": round(time.time() - t0, 1),
               "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.record.parent.mkdir(parents=True, exist_ok=True)
        with open(self.record, "a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.cache[key] = rec
        return rec


def parse_json(text: str) -> dict | None:
    t = (text or "").strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        t = t.strip("`")
        t = t[t.find("{"): t.rfind("}") + 1]
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            return None
