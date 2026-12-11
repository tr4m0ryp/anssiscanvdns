"""Activity log for DoH queries: one line per query, one file per UTC day.

Line format: <epoch> <client-ip> <GET|POST> <qtype> <qname> <user-agent>
GET and POST matter: they tell the Mac (GET, no user agent) apart from the
Windows clients (POST), which share the home IP. Files older than KEEP_DAYS
are deleted on the first write of each new day.
"""

import os
import struct
import threading
import time
from pathlib import Path

DIR = Path.home() / ".local/state/anssiscanvdns/doh-queries"
KEEP_DAYS = 60
TYPES = {1: "A", 28: "AAAA", 5: "CNAME", 65: "HTTPS", 64: "SVCB", 12: "PTR",
         15: "MX", 16: "TXT", 2: "NS", 6: "SOA", 33: "SRV"}

_lock = threading.Lock()
_day = ""


def question(query: bytes) -> tuple[str, str]:
    """First question's (name, type) from a DNS query; ('?', '?') if unparsable."""
    try:
        i, labels = 12, []
        while query[i]:
            n = query[i]
            labels.append(query[i + 1:i + 1 + n].decode("ascii", "replace"))
            i += n + 1
        qtype = struct.unpack("!H", query[i + 1:i + 3])[0]
        return ".".join(labels) or ".", TYPES.get(qtype, str(qtype))
    except (IndexError, struct.error):
        return "?", "?"


def _prune(now: float) -> None:
    for f in DIR.glob("*.log"):
        if now - f.stat().st_mtime > KEEP_DAYS * 86400:
            f.unlink(missing_ok=True)


def record(client: str, method: str, ua: str, query: bytes) -> None:
    global _day
    name, qtype = question(query)
    now = time.time()
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    ua = (ua or "-").replace("\n", " ")[:120]
    line = f"{now:.3f} {client or '-'} {method} {qtype} {name} {ua}\n"
    try:
        with _lock:
            if day != _day:
                DIR.mkdir(parents=True, exist_ok=True)
                os.chmod(DIR, 0o700)
                _prune(now)
                _day = day
            with open(DIR / f"{day}.log", "a") as f:
                f.write(line)
    except OSError:
        pass  # logging must never break resolution
