"""Generate micro-abstracts with unique locators, counterfactuals and nulls."""

import random
from dataclasses import asdict, dataclass
from hashlib import blake2s


@dataclass(frozen=True)
class Task:
    prompt: str
    answer: str
    citation: str
    depth: float
    language: str

    def record(self):
        return asdict(self)


def code(seed, index):
    return blake2s(f"{seed}/{index}".encode(), digest_size=6).hexdigest().upper()


def build(seed, count):
    if count < 5:
        raise ValueError("Need at least 5 records")
    rng = random.Random(seed)
    zh = seed % 2 == 1
    absent = seed % 5 == 4
    pos = (0.1, 0.5, 0.9)[(seed // 2) % 3]
    slot = round((count - 1) * pos)
    target = f"R-{code(seed, -1)}"
    lines = []
    for i in range(count):
        # Every other record, including near-matches, is a distractor.
        key = target if i == slot and not absent else f"R-{code(seed, i)}"
        if i == (slot + 1) % count:
            key = target + "B"
        ref = f"S{i + 1:06d}"
        value = str(rng.randint(100000, 999999))
        if i == slot:
            answer, cite = value, ref
        if zh:
            lines.append(
                f"[{ref}] 站点 {key} 在复测中记录了 {value} 个粒子。初测值为 {value[::-1]}。"
            )
        else:
            lines.append(
                f"[{ref}] Station {key} recorded {value} particles on retest. The initial count was {value[::-1]}."
            )
    query = (
        f"站点 {target} 的复测粒子数是多少？站点编号须完全一致。"
        if zh
        else f"What was the retest count at station {target}? Match the complete station ID."
    )
    prompt = (
        "Use only the records. Return JSON with string keys answer (digits only) and citation (source ID without brackets). If missing, use UNKNOWN and NONE respectively.\n"
        + "\n".join(lines)
        + "\n"
        + query
    )
    return Task(
        prompt,
        "UNKNOWN" if absent else answer,
        "NONE" if absent else cite,
        pos,
        "zh" if zh else "en",
    )


def fit(seed, window, measure):
    """Fit raw content to 95–98% of context, leaving room for template + output."""
    lo, hi = 5, window
    size = window // 36
    best = None
    for _ in range(14):
        size = max(lo, min(hi, size))
        if lo > hi:
            break
        t = build(seed, size)
        length = measure(t.prompt)
        if length <= 0:
            raise ValueError("Empty tokenization")
        if length <= 0.98 * window:
            best = t, length
            if length >= 0.95 * window:
                return best
            lo = size + 1
        else:
            hi = size - 1
        size = round(size * 0.965 * window / length)
    if not best or best[1] < 0.95 * window:
        raise ValueError("Could not fit context")
    return best
