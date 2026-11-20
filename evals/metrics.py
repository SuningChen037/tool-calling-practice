def aggregate_metric(results:list[dict], metric_name: str) -> dict:
    pass_cnt = 0 
    fail_cnt = 0 
    not_applicable_cnt = 0 
    not_evaluated_cnt = 0 
    total = len(results)
    
    pass_rate = 0
    for result in results:
        print(result)
        score = result.get("scores", {}).get(metric_name, {})
        passed = score.get("passed")
        not_evaluated = score.get("not_evaluated")
        not_applicable = score.get("not_applicable")
        
        if not_evaluated:
            not_evaluated_cnt += 1 
        elif passed is True:
            pass_cnt += 1
        elif passed is False:
            fail_cnt += 1 
        elif not_applicable:
            not_applicable_cnt += 1
        else:
            raise ValueError(f"Invalid metric score:{score}")
    applicable_cnt = total - not_applicable_cnt - not_evaluated_cnt
    if applicable_cnt > 0: 
        pass_rate = (pass_cnt) / applicable_cnt
    else:
        pass_rate = None
    evaluated = pass_cnt + fail_cnt 
    evaluated_rate = evaluated/total
    return {
        "passed": pass_cnt,
        "failed": fail_cnt,
        "not_applicable": not_applicable_cnt,
        "not_evaluated": not_evaluated_cnt,
        "total": total,
        "pass_rate": pass_rate,
        "evaluated_rate": evaluated_rate
    }
