"""Lesson 13 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""

import hashlib
import hmac


def verify_weights(content, manifest, trusted_keys):
    """TODO 1: verify checksum and signature before loading weights."""
    raise NotImplementedError("TODO 1: implement verify_weights in exercises.py")


def authorize_storage(principal, action, key, grants):
    """TODO 2: allow only if a grant covers this action and key prefix."""
    raise NotImplementedError("TODO 2: implement authorize_storage in exercises.py")


def checkpoint_durable(ckpt):
    """TODO 3: durability and immutability of a checkpoint."""
    raise NotImplementedError("TODO 3: implement checkpoint_durable in exercises.py")
