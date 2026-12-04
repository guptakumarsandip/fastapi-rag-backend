import re

def fixed_chunks(text: str, size: int, overlap: int) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > 0 and 0 <= overlap < size.")
    clean = text.strip()
    if not clean:
        return []
    chunks: list[str] = []
    step = size - overlap
    for start in range(0, len(clean), step):
        part = clean[start:start + size].strip()
        if part:
            chunks.append(part)
    return chunks

def recursive_chunks(text: str, size: int, overlap: int) -> list[str]:
    """Split on paragraph, sentence, then character boundaries; enforce max size."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > 0 and 0 <= overlap < size.")
    text = text.strip()
    if not text:
        return []
    units = re.split(r"(?<=[.!?])\s+|\n\s*\n", text)
    packed: list[str] = []
    current = ""
    for unit in units:
        unit = unit.strip()
        if not unit:
            continue
        if len(unit) > size:
            if current:
                packed.append(current)
                current = ""
            packed.extend(fixed_chunks(unit, size, overlap))
            continue
        candidate = f"{current}\n{unit}".strip() if current else unit
        if len(candidate) <= size:
            current = candidate
        else:
            if current:
                packed.append(current)
            current = unit
    if current:
        packed.append(current)
    if overlap == 0:
        return packed
    # Add a short tail from the previous chunk to the next, respecting the limit.
    overlapped: list[str] = []
    for index, chunk in enumerate(packed):
        if index:
            prefix = packed[index - 1][-overlap:]
            chunk = f"{prefix} {chunk}"[:size]
        overlapped.append(chunk)
    return overlapped

def chunk_text(text: str, strategy: str, size: int, overlap: int) -> list[str]:
    if strategy == "fixed":
        return fixed_chunks(text, size, overlap)
    if strategy == "recursive":
        return recursive_chunks(text, size, overlap)
    raise ValueError("strategy must be 'fixed' or 'recursive'")
