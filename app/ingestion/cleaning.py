from app.utils.text import normalize_whitespace


def combine_title_text(title: str | None, text: str) -> str:
    parts = [part.strip() for part in [title or "", text] if part and str(part).strip()]
    combined = "\n\n".join(parts)
    return normalize_whitespace(combined)
