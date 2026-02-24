from typing import List

SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def chunk_text(text: str, max_size: int, overlap: int) -> List[str]:
    if not text:
        return []
    chunks = _split_recursive(text, max_size, SEPARATORS)
    return _apply_overlap(chunks, overlap)


def _split_recursive(text: str, max_size: int, seps: List[str]) -> List[str]:
    if len(text) <= max_size:
        return [text]
    for idx, sep in enumerate(seps):
        if sep == "":
            return [text[i : i + max_size] for i in range(0, len(text), max_size)]
        parts = text.split(sep)
        if len(parts) == 1:
            continue
        chunks: List[str] = []
        current = ""
        for part in parts:
            candidate = part if not current else current + sep + part
            if len(candidate) <= max_size:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                if len(part) > max_size:
                    chunks.extend(_split_recursive(part, max_size, seps[idx + 1 :]))
                    current = ""
                else:
                    current = part
        if current:
            chunks.append(current)
        return chunks
    return [text]


def _apply_overlap(chunks: List[str], overlap: int) -> List[str]:
    if overlap <= 0 or len(chunks) <= 1:
        return chunks
    overlapped: List[str] = [chunks[0]]
    for i in range(1, len(chunks)):
        prev = chunks[i - 1]
        prefix = prev[-overlap:] if overlap < len(prev) else prev
        overlapped.append(prefix + chunks[i])
    return overlapped
