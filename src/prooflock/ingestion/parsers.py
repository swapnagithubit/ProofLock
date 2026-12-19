import re


def normalize_text(raw_text: str) -> str:
    # Remove null bytes and non-printable control characters (keep tabs/newlines)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw_text)
    # Normalize CRLF/CR to LF
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse 3+ consecutive blank lines into 2
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    # Trim trailing spaces per line
    lines = [line.rstrip() for line in cleaned.split("\n")]
    return "\n".join(lines).strip()


def infer_title(text: str, fallback_stem: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or fallback_stem
        return stripped[:120]
    return fallback_stem