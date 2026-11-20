from evals.metrics import aggregate_metric

def build_report(results: list[dict]) -> dict:
    # TODO 1: Collect metric names
    metric_names = set()
    status_counts = {}
    for result in results:
        status = result.get("status", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
        metric_names.update(result.get("scores", {}).keys())
    # TODO 2: Aggregate each metric
    aggregated_metric = {}
    for metric in metric_names:
        aggregated_metric[metric] = aggregate_metric(results, metric)
    # TODO 3: Return report
    return {
        "total_cases": len(results),
        "metrics":aggregated_metric,
        "status_counts": status_counts
    }