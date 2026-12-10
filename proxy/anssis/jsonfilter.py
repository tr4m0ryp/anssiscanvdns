"""Remove matching elements from JSON API responses.

Canvas builds dashboards, to-do lists, the planner, calendar and inbox from
JSON arrays. Dropping every array element whose serialized form matches a
pattern (a course id or code) erases that course from all of them without
knowing each endpoint's shape. Session-authenticated Canvas responses may
start with the `while(1);` anti-hijacking prefix, which is kept.
"""

import json
import re

PREFIX = "while(1);"


def _hit(pattern: re.Pattern, node) -> bool:
    return pattern.search(json.dumps(node, ensure_ascii=False)) is not None


def _walk(node, pattern: re.Pattern) -> tuple[object, int]:
    if isinstance(node, list):
        kept, dropped = [], 0
        for item in node:
            if isinstance(item, (dict, list)) and _hit(pattern, item):
                dropped += 1
                continue
            item, n = _walk(item, pattern)
            kept.append(item)
            dropped += n
        return kept, dropped
    if isinstance(node, dict):
        dropped = 0
        for k in list(node):
            # A key naming the item ("course_59995" in /users/self/colors)
            # removes the entry; an embedded object about it becomes null
            # (GraphQL legacyNode/node lookups, nested "course" objects).
            if pattern.search(json.dumps(k, ensure_ascii=False)):
                del node[k]
                dropped += 1
                continue
            v = node[k]
            if isinstance(v, dict) and _hit(pattern, v):
                node[k] = None
                dropped += 1
                continue
            node[k], n = _walk(v, pattern)
            dropped += n
        return node, dropped
    return node, 0


def drop(text: str, pattern: re.Pattern, within: tuple = ()) -> tuple[str, int]:
    """Return (new_text, number_of_elements_dropped)."""
    prefix = PREFIX if text.startswith(PREFIX) else ""
    try:
        data = json.loads(text[len(prefix):])
    except ValueError:
        return text, 0
    data, n = _walk(data, pattern, within, not within)
    if not n:
        return text, 0
    return prefix + json.dumps(data, ensure_ascii=False, separators=(",", ":")), n


def leaks(text: str, pattern: re.Pattern) -> bool:
    """True if the (already filtered) body still mentions a matching item."""
    return pattern.search(text) is not None
