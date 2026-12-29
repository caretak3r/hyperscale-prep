import pytest

from data import create, implementation, read_rows
from loadtest import percentile
from querycheck import QueryVerifier

impl = implementation()


@pytest.fixture(scope="module")
def qv():
    return QueryVerifier(read_rows(".state/events.jsonl"))


@pytest.fixture(scope="module")
def row():
    return read_rows(".state/rl.jsonl")[0]


def facts(qv, sql, row):
    return qv.inspect(sql, row["expected"])


def test_todo1_labels():
    assert impl.completion_labels([1, 2, 3], [4, 5]) == [-100, -100, -100, 4, 5]
    with pytest.raises(ValueError):
        impl.completion_labels([1], [])


def test_todo2_advantages():
    assert impl.group_advantages([1, 1, 1, 1]) == [0, 0, 0, 0]
    assert impl.group_advantages([0, 1]) == pytest.approx([-1, 1])
    result = impl.group_advantages([0, 0, 1, 1])
    assert sum(result) == pytest.approx(0)
    with pytest.raises(ValueError):
        impl.group_advantages([1])


def test_todo3_reward_accepts_correct_queries(qv, row):
    assert impl.strict_reward(facts(qv, row["target"], row)) == 1.0
    # Equivalent SQL written differently, and a Markdown fence, must still pass.
    a = row["alert"]
    alt = f"SELECT event_id FROM events WHERE host = '{a['host']}' AND tenant = '{a['tenant']}';"
    assert impl.strict_reward(facts(qv, alt, row)) == 1.0
    assert impl.strict_reward(facts(qv, "```sql\n" + row["target"] + "\n```", row)) == 1.0


def test_todo3_reward_rejects_broad_and_unsafe_queries(qv, row):
    a = row["alert"]
    other = "tenant-b" if a["tenant"] == "tenant-a" else "tenant-a"
    for bad in [
        "SELECT event_id FROM events",
        f"SELECT event_id FROM events WHERE host = '{a['host']}'",
        f"SELECT * FROM events WHERE host = '{a['host']}'",
        row["target"].replace("ORDER BY", "OR 1=1 ORDER BY"),
        f"SELECT event_id FROM events WHERE tenant = '{other}' AND host = '{a['host']}'",
        row["target"] + "; DROP TABLE events",
        "DELETE FROM events",
        "SELECT name FROM sqlite_master",
        "Here is the query: " + row["target"],
        "",
    ]:
        assert impl.strict_reward(facts(qv, bad, row)) == 0.0, bad


def test_todo3_reward_partial_credit_is_small(qv, row):
    ids = row["expected"]["event_ids"]
    if len(ids) < 2:
        pytest.skip("case has one expected event")
    a = row["alert"]
    partial = (f"SELECT event_id FROM events WHERE tenant = '{a['tenant']}' AND host = '{a['host']}' "
               f"AND event_id = '{ids[0]}'")
    score = impl.strict_reward(facts(qv, partial, row))
    assert 0.0 <= score < 0.5


def test_todo4_distillation():
    rows = [{**r, "output": " " + r["target"] + " "} for r in read_rows(".state/train.jsonl")[:2]]
    selected = impl.select_distillation(rows, [1.0, 0.0])
    assert len(selected) == 1 and selected[0]["target"] == rows[0]["target"]
    with pytest.raises(ValueError):
        impl.select_distillation([{**rows[0], "split": "test"}], [1.0])
    with pytest.raises(ValueError):
        impl.select_distillation(rows, [1.0])


def test_todo5_cost():
    r = impl.cost_report(1000, 3600, 10, 2.0, training_dollars=20, amortized_cases=100)
    assert r["dollars_per_million_tokens"] == pytest.approx(2000)
    assert r["total_dollars_per_resolved_case"] == pytest.approx(0.4)
    assert impl.cost_report(1000, 10, 0, 1)["total_dollars_per_resolved_case"] is None
    with pytest.raises(ValueError):
        impl.cost_report(0, 10, 1, 1)


def test_data_splits_and_weak_verifier(qv, row):
    from sandbox import Sandbox
    train, test = create("train", 9, 1), create("test", 9, 2)
    assert not ({r["alert"]["host"] for r in train} & {r["alert"]["host"] for r in test})
    # The weak reward is deliberately gameable by a broad query.
    assert qv.weak_reward("SELECT event_id FROM events", row["expected"]) == 1.0
    with Sandbox(mode="local") as s:
        assert s.verify(["SELECT event_id FROM events"], [row["expected"]], "weak") == [1.0]
    assert percentile([1, 2, 3, 4], 99) == 4
