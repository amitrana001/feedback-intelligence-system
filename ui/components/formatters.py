from __future__ import annotations


def pct(value: float | None, digits: int = 1) -> str:
    v = float(value or 0.0) * 100
    return f"{v:.{digits}f}%"


def score(value: float | None, digits: int = 2) -> str:
    return f"{float(value or 0.0):.{digits}f}"


def truncate(text: str | None, size: int = 180) -> str:
    t = text or ""
    if len(t) <= size:
        return t
    return t[:size].rstrip() + "…"
