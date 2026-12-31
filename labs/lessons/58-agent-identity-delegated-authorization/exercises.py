"""Lesson 58 lab: functions you write.

Implement each TODO, then run `make test`. The reference implementation is in
reference/solution.py; `make test-reference` checks it.
"""


def exchange_token(subject_token, actor_token, requested_scopes, agent_scopes, require_actor=True):
    """TODO 1: delegated token exchange."""
    raise NotImplementedError("TODO 1: implement exchange_token in exercises.py")


def authorize_action(token, action, policies, approvals, killed_agents=()):
    """TODO 2: authorization with step-up and kill switch."""
    raise NotImplementedError("TODO 2: implement authorize_action in exercises.py")


def kill_switch(agents, token_ttl_s, cache_ttl_s, revoke_push=False):
    """TODO 3: kill-switch propagation time."""
    raise NotImplementedError("TODO 3: implement kill_switch in exercises.py")
