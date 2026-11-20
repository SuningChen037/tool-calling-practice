from evals.metrics import aggregate_metric

def test_mixed_results():
    results = [
        {"scores": {"tool_selection": {"passed": True}}},
        {"scores": {"tool_selection": {"passed": False}}},
        {"scores": {"tool_selection": {"passed": None, "not_applicable": True}}},
    ]

    summary = aggregate_metric(results, "tool_selection")

    assert summary["passed"] == 1
    assert summary["failed"] == 1
    assert summary["not_applicable"] == 1
    assert summary["total"] == 3
    assert summary["pass_rate"] == 0.5

def test_all_passed():
    results = [
        {"scores": {"tool_selection": {"passed": True}}},
        {"scores": {"tool_selection": {"passed": True}}},
        {"scores": {"tool_selection": {"passed": True}}},
    ]

    summary = aggregate_metric(results, "tool_selection")

    assert summary["passed"] == 3
    assert summary["failed"] == 0
    assert summary["not_applicable"] == 0
    assert summary["total"] == 3
    assert summary["pass_rate"] == 1

def test_all_not_applicable():
    results = [
        {"scores": {"tool_selection": {"passed": None, "not_applicable": True}}},
        {"scores": {"tool_selection": {"passed": None, "not_applicable": True}}},
        {"scores": {"tool_selection": {"passed": None, "not_applicable": True}}},
    ]

    summary = aggregate_metric(results, "tool_selection")

    assert summary["passed"] == 0
    assert summary["failed"] == 0
    assert summary["not_applicable"] == 3
    assert summary["total"] == 3
    assert summary["pass_rate"] == None