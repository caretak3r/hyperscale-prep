def completion_labels(prompt_ids, completion_ids):
    """TODO 1: Mask prompt tokens with -100 and keep completion tokens as labels."""
    raise NotImplementedError("TODO 1: implement completion_labels in exercises.py")


def group_advantages(rewards):
    """TODO 2: Normalize rewards within one group of generated completions."""
    raise NotImplementedError("TODO 2: implement group_advantages in exercises.py")


def strict_reward(facts):
    """TODO 3: Score one generated SQL query from the facts returned by the verifier.

    Return 1.0 only for a valid single-column query whose result is exactly the
    expected event_ids. Return 0.0 for invalid queries, extra rows, or any other
    tenant's events. You may give small partial credit (below 0.5) to a safe
    query that returns only correct rows but misses some.
    """
    raise NotImplementedError("TODO 3: implement strict_reward in exercises.py")


def select_distillation(rows, rewards):
    """TODO 4: Keep only verified teacher outputs and reject test-set data."""
    raise NotImplementedError("TODO 4: implement select_distillation in exercises.py")


def cost_report(total_tokens, elapsed_seconds, resolved_cases, gpu_dollars_per_hour, training_dollars=0.0, amortized_cases=10000):
    """TODO 5: Calculate throughput, cost per million tokens, and cost per resolved case."""
    raise NotImplementedError("TODO 5: implement cost_report in exercises.py")
