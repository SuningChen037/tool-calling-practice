from evals.report import build_report

def test_build_report():
    results = [
        {
            "test_case_id": "drug_001",
            "status": "completed",
            "scores": {
                "tool_selection": {"passed": True},
                "tool_arguments": {"passed": True}
            }
        },
        {
            "test_case_id": "drug_002",
            "status": "completed",
            "scores": {
                "tool_selection": {"passed": False},
                "tool_arguments": {"passed": None , "not_applicable": True}
            }
        },
        {
            "test_case_id": "drug_003",
            "status": "max_steps_exceeded",
            "scores": {
                "tool_selection": {"passed": False},
                "tool_arguments": {"passed": None , "not_applicable": True}
            }
        }
    ]

    report = build_report(results)

    # TODO: Write assertions
    assert report["total_cases"] == 3
    assert report["status_counts"]["completed"] == 2
    assert report["status_counts"]["max_steps_exceeded"] == 1

    assert report["metrics"]["tool_selection"]["passed"] == 1
    assert report["metrics"]["tool_selection"]["failed"] == 2
    assert report["metrics"]["tool_selection"]["pass_rate"] == 1/3

    assert report["metrics"]["tool_arguments"]["not_applicable"] == 2
    assert report["metrics"]["tool_arguments"]["pass_rate"] == 1

def test_empty_report():
    report = build_report([])

    assert report["total_cases"] == 0
    assert report["metrics"] == {}
    assert report["status_counts"] == {}

def test_report_excludes_infrastructure_errors():
    results = [
        {
            "status": "completed",
            "scores": {
                "answer_facts": {
                    "passed": True,
                    "not_applicable": False
                }
            }
        },
        {
            "status": "completed",
            "scores": {
                "answer_facts": {
                    "passed": False,
                    "not_applicable": False
                }
            }
        },
        {
            "status": "infrastructure_error",
            "scores": {
                "answer_facts": {
                    "passed": None,
                    "not_applicable": False,
                    "not_evaluated": True
                }
            }
        }
    ]

    report = build_report(results)

    metrics = report["metrics"]["answer_facts"]

    assert metrics["passed"] == 1
    assert metrics["failed"] == 1
    assert metrics["not_evaluated"] == 1
    assert metrics["pass_rate"] == 0.5
    assert metrics["evaluated_rate"] == 2/3
