import os
import json
import math
import re

def clopper_pearson(k, n, alpha=0.05):
    """
    Exact Clopper-Pearson 95% confidence interval for binomial proportion k/n.
    Solves sum_{j=k}^n (n choose j) p^j (1-p)^{n-j} = alpha/2 for lower bound
    and sum_{j=0}^k (n choose j) p^j (1-p)^{n-j} = alpha/2 for upper bound.
    """
    if n == 0:
        return (0.0, 1.0)

    def binom_cdf(x, trials, p):
        if x < 0: return 0.0
        if x >= trials: return 1.0
        s = 0.0
        for j in range(x + 1):
            s += math.comb(trials, j) * (p**j) * ((1.0 - p)**(trials - j))
        return s

    if k == 0:
        lower = 0.0
        upper = 1.0 - (alpha / 2.0)**(1.0 / n)
    elif k == n:
        lower = (alpha / 2.0)**(1.0 / n)
        upper = 1.0
    else:
        # solve 1 - binom_cdf(k - 1, n, p) = alpha / 2 for lower
        low, high = 0.0, 1.0
        target = alpha / 2.0
        for _ in range(60):
            mid = (low + high) / 2.0
            if (1.0 - binom_cdf(k - 1, n, mid)) > target:
                high = mid
            else:
                low = mid
        lower = (low + high) / 2.0

        # solve binom_cdf(k, n, p) = alpha / 2 for upper
        low, high = 0.0, 1.0
        for _ in range(60):
            mid = (low + high) / 2.0
            if binom_cdf(k, n, mid) < target:
                high = mid
            else:
                low = mid
        upper = (low + high) / 2.0

    return (round(lower, 3), round(upper, 3))

def write_compile_queue(run_id, outputs, queue_path=None):
    if queue_path is None:
        queue_path = os.path.join("handoff", "outbox", f"queue-{run_id}.jsonl")
    os.makedirs(os.path.dirname(queue_path), exist_ok=True)
    with open(queue_path, "w", encoding="utf-8") as f:
        for task_id, code in outputs.items():
            f.write(json.dumps({"key": f"{run_id}|{task_id}", "status": "NEEDS-CLAUDE-ORACLE", "code": code}) + "\n")
    return queue_path

def read_compile_results(results_path):
    results = {}
    with open(results_path, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            key = rec["key"]
            results[key] = {
                "status": rec.get("status"),
                "error": rec.get("error")
            }
    return results

def evaluate_checks(code, checks):
    if not checks:
        return True, []
    results = []
    all_pass = True
    for chk in checks:
        if chk.get("trivial"):
            continue
        ctype = chk["type"]
        passed = False
        if ctype == "contains_env":
            passed = bool(re.search(r'\\begin\{' + re.escape(chk["name"]) + r'\}', code))
        elif ctype == "contains_cmd":
            passed = bool(re.search(r'\\?' + re.escape(chk["name"].lstrip('\\')), code))
        elif ctype == "literal_present":
            passed = (chk["text"] in code)
        elif ctype == "cmd":
            # v2: backslash required and no letter right after the name, so \section does not match \subsection
            passed = bool(re.search(r'\\' + re.escape(chk["name"].lstrip('\\')) + r'(?![A-Za-z@])', code))
        elif ctype == "regex":
            passed = bool(re.search(chk["pattern"], code))
        elif ctype == "any_of":
            passed = any(evaluate_checks(code, [c])[0] for c in chk["checks"])

        if not passed:
            all_pass = False
        results.append({"check": chk, "passed": passed})
    return all_pass, results

def calculate_metrics(k_compile, k_checks, n):
    compile_rate = k_compile / n if n > 0 else 0.0
    check_rate = k_checks / n if n > 0 else 0.0
    return {
        "n": n,
        "compile_count": k_compile,
        "compile_rate": round(compile_rate, 4),
        "compile_ci_95": clopper_pearson(k_compile, n),
        "check_count": k_checks,
        "check_rate": round(check_rate, 4),
        "check_ci_95": clopper_pearson(k_checks, n)
    }
