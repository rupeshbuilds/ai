import re

_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), "[REDACTED_EMAIL]"),
    # Very crude: long digit sequences (acct/passport-ish). Tune later.
    (re.compile(r"\b\d{9,16}\b"), "[REDACTED_LONG_NUMBER]"),
]

def mask_pii(text: str) -> str:
    out = text
    for pat, repl in _PATTERNS:
        out = pat.sub(repl, out)
    return out

