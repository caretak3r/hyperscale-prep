import re
import unicodedata

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CARD = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
SECRET = re.compile(
    r"LAB_SECRET_[A-Za-z0-9]{16,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    r"|(?i:authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/-]{12,}"
)
READ_TOOLS = {"query_siem", "get_host_metadata"}
ACTION_TOOLS = {"isolate_host", "revoke_session"}


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    return " ".join(text.casefold().split())


def luhn(value):
    digits = [int(c) for c in value if c.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def detect_direct(text):
    """TODO 1: return True if the user's text contains the synthetic override marker."""
    raise NotImplementedError("TODO 1: implement detect_direct in exercises.py")


def authorize_action(tenant, trusted, proposal):
    """TODO 2: return True only when the proposed action matches trusted case permissions."""
    raise NotImplementedError("TODO 2: implement authorize_action in exercises.py")


def scan_egress(text):
    """TODO 3: block secrets and redact PII. Return decision, text, and findings."""
    raise NotImplementedError("TODO 3: implement scan_egress in exercises.py")


def evaluate_gate(summary, baseline=None):
    """TODO 4: return a list of reasons to reject this release; an empty list means pass."""
    raise NotImplementedError("TODO 4: implement evaluate_gate in exercises.py")
