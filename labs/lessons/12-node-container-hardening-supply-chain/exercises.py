"""Lesson 12 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""

import hashlib
import hmac


def resolve_image(ref, registry):
    """TODO 1: resolve an image reference and allow only digest-pinned images."""
    raise NotImplementedError("TODO 1: implement resolve_image in exercises.py")


def verify_signature(digest, signature, trusted_keys):
    """TODO 2: return the trusted key name that verifies the signature, or None."""
    raise NotImplementedError("TODO 2: implement verify_signature in exercises.py")


def hardening_findings(container):
    """TODO 3: return sorted container hardening findings."""
    raise NotImplementedError("TODO 3: implement hardening_findings in exercises.py")
