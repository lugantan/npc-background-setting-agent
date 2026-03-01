from __future__ import annotations

from typing import Iterable

FRIENDLY_THRESHOLD = 70
NEUTRAL_THRESHOLD = 40

POSITIVE_KEYWORDS: tuple[str, ...] = ("谢谢", "合作", "帮助", "信任", "peace")
NEGATIVE_KEYWORDS: tuple[str, ...] = ("威胁", "攻击", "背叛", "欺骗", "kill")


def evaluate_behavior_mode(affinity: int) -> str:
    if affinity >= FRIENDLY_THRESHOLD:
        return "friendly"
    if affinity >= NEUTRAL_THRESHOLD:
        return "neutral"
    return "hostile"


def apply_affinity_delta(current: int, delta: int) -> int:
    return max(0, min(100, current + delta))


def infer_affinity_delta(player_input: str) -> int:
    text = player_input.lower()
    pos_hits = _count_hits(text, POSITIVE_KEYWORDS)
    neg_hits = _count_hits(text, NEGATIVE_KEYWORDS)
    return (pos_hits * 8) - (neg_hits * 10)


def _count_hits(text: str, keywords: Iterable[str]) -> int:
    return sum(1 for kw in keywords if kw.lower() in text)
