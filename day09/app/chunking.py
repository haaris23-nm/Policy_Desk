"""Split Markdown documents into heading-based sections and overlapping word windows."""


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Return (section_title, body_text) pairs split on level-2 headings."""
    sections: list[tuple[str, str]] = []
    heading = "General"
    lines: list[str] = []

    for raw_line in markdown.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("## "):
            body = "\n".join(lines).strip()
            if body:
                sections.append((heading, body))
            heading = stripped[3:].strip() or "General"
            lines = []
        elif stripped.startswith("# ") and not sections and not lines:
            # Skip top-level document title line when it precedes section headings.
            continue
        else:
            lines.append(raw_line)

    tail = "\n".join(lines).strip()
    if tail:
        sections.append((heading, tail))
    return sections


def split_words(text: str, max_words: int = 120, overlap: int = 20) -> list[str]:
    """Cut long text into windows that share a few words at the edges."""
    if overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    words = text.split()
    pieces: list[str] = []
    start = 0
    while start < len(words):
        pieces.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
        start += max_words - overlap
    return pieces


def chunk_document(markdown: str, max_words: int = 120) -> list[tuple[str, str]]:
    """Split a Markdown document into (section, chunk_text) pairs."""
    return [
        (section, piece)
        for section, body in split_sections(markdown)
        for piece in split_words(body, max_words)
    ]
