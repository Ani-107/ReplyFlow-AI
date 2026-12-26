"""Deterministic capacity model. Costs are arbitrary units, delays use a virtual clock."""

import hashlib
import json
import os
from collections import Counter, deque
from math import ceil

from intelligence.privacy import redact
from intelligence.rules import contact_restriction, flags
from simulation import DATA, predict


class Router:
    def __init__(self, shared=False):
        self.cache = {}
        self.shared = None
        if shared and os.getenv("FIELD_REDIS"):
            import redis

            self.shared = redis.from_url(
                os.environ["FIELD_REDIS"],
                decode_responses=True,
                socket_connect_timeout=0.3,
                socket_timeout=0.3,
            )
        self.stats = Counter()
        self.times = deque(maxlen=1000)
        self.failures = 0
        self.open_until = 0

    def route(self, text, mode, tenant, role, index=0, fault=""):
        text = redact(text)
        row = {"subject": "", "body": text}
        kind = predict(row)
        safe = not (flags(row) or contact_restriction(row))
        small = safe and kind in {
            "Pricing",
            "Service information",
            "Follow-up",
            "Booking",
            "Cancellation",
        }
        hardened = mode == "hardened"
        key = (
            "rf:mock:v1:"
            + hashlib.sha256(json.dumps([tenant, role, text]).encode()).hexdigest()
        )
        stats = self.stats
        stats["requests"] += 1

        def finish(source, latency, result):
            self.times.append(latency)
            stats[source] += 1
            return dict(
                source=source, virtual_ms=latency, category=result, review_required=True
            )

        if hardened and small:
            try:
                label = self.shared.get(key) if self.shared else self.cache.get(key)
            except Exception:
                stats["cache_errors"] += 1
                label = None
            if label == kind:
                return finish("hit", 3, label)
        model = "small" if hardened and small else "large"
        elapsed = 0
        if not hardened or index >= self.open_until:
            for attempt in range(3 if hardened else 1):
                delay = 40 if model == "small" else 220
                limit = 250 if hardened else 1000
                if fault == "timeout":
                    delay = 1200
                elapsed += min(limit, delay)
                stats["units"] += 1 if model == "small" else 10
                stats["attempts"] += 1
                if delay > limit:
                    break
                if fault in ("429", "503"):
                    if hardened and attempt < 2:
                        elapsed += 10 * (2**attempt)
                        stats["retries"] += 1
                    continue
                self.failures = 0
                if hardened and small:
                    try:
                        if self.shared:
                            self.shared.setex(key, 300, kind)
                        elif len(self.cache) < 1024:
                            self.cache[key] = kind
                    except Exception:
                        stats["cache_errors"] += 1
                return finish(model, elapsed, kind)
            self.failures += 1
            if self.failures >= 3:
                self.open_until = index + 6
        if not hardened:
            return finish("failure", elapsed, None)
        stats["fallback_attempts"] += 1
        stats["units"] += 2
        return finish("fallback", elapsed + 60, kind)

    def report(self):
        return {
            **self.stats,
            "p95_virtual_ms": sorted(self.times)[ceil(0.95 * len(self.times)) - 1],
        }


def benchmark():
    messages = [
        json.loads(x)
        for x in (DATA / "messages.jsonl").read_text(encoding="utf8").splitlines()
    ]
    results = {}
    for mode in ["baseline", "hardened"]:
        router = Router()
        for i, row in enumerate(messages * 2):
            fault = {0: "timeout", 1: "429", 2: "503"}.get(i % 50, "")
            router.route(
                row["subject"] + " " + row["body"], mode, "north", "employee", i, fault
            )
        results[mode] = router.report()
    return results
