import math


def completion_labels(prompt_ids, completion_ids):
    if not prompt_ids or not completion_ids:
        raise ValueError("prompt and completion must both contain tokens")
    return [-100] * len(prompt_ids) + list(completion_ids)


def group_advantages(rewards):
    if len(rewards) < 2:
        raise ValueError("at least two rewards are required")
    mean = sum(rewards) / len(rewards)
    variance = sum((r - mean) ** 2 for r in rewards) / len(rewards)
    std = math.sqrt(variance)
    if std < 1e-8:
        return [0.0 for _ in rewards]
    return [(r - mean) / std for r in rewards]


def strict_reward(facts):
    """Shaped, strict reward for one generated SQL query.

    facts comes from querycheck.QueryVerifier.inspect:
      valid, single_column, exact, has_all_expected, extra_rows, cross_tenant
    """
    if not facts["valid"] or not facts["single_column"]:
        return 0.0
    # Reward shaping: any extra row or any other tenant's event earns nothing,
    # even if every expected event is present. This removes the broad-query hack.
    if facts["cross_tenant"] or facts["extra_rows"] > 0:
        return 0.0
    if facts["exact"]:
        return 1.0
    # Small partial credit for a safe query that returns only correct rows but
    # misses some. It must stay well below 1 so incomplete answers never win.
    if facts["returned"] > 0 and not facts["has_all_expected"]:
        return 0.2
    return 0.0


def select_distillation(rows, rewards):
    if len(rows) != len(rewards):
        raise ValueError("rows and rewards must have the same length")
    selected = []
    for row, reward in zip(rows, rewards):
        if row.get("split") == "test":
            raise ValueError("test data cannot be used for distillation")
        if reward == 1.0:
            selected.append({
                "id": row["id"],
                "split": row["split"],
                "prompt": row["prompt"],
                "expected": row["expected"],
                "target": row["output"].strip(),
            })
    return selected


def cost_report(total_tokens, elapsed_seconds, resolved_cases, gpu_dollars_per_hour, training_dollars=0.0, amortized_cases=10000):
    if total_tokens <= 0 or elapsed_seconds <= 0 or gpu_dollars_per_hour < 0:
        raise ValueError("tokens and time must be positive; hourly cost cannot be negative")
    if resolved_cases < 0 or training_dollars < 0 or amortized_cases <= 0:
        raise ValueError("invalid case count or training cost")
    serving = elapsed_seconds / 3600 * gpu_dollars_per_hour
    serving_per_case = serving / resolved_cases if resolved_cases else None
    training_per_case = training_dollars / amortized_cases
    return {
        "counted_tokens_per_second": total_tokens / elapsed_seconds,
        "serving_dollars": serving,
        "dollars_per_million_tokens": serving / total_tokens * 1_000_000,
        "serving_dollars_per_resolved_case": serving_per_case,
        "total_dollars_per_resolved_case": (
            serving_per_case + training_per_case if serving_per_case is not None else None
        ),
    }
