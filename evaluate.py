"""Summarise student-visible practice results and the agent's shadow eligibility."""
import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

def paired_eligibility(row):
    evidence = row.get("evidence") or {}
    confidence = row.get("confidence")
    if not isinstance(confidence, (float, int)):
        return None
    try:
        amount = Decimal(str(evidence["amount_rm"]))
        allowed = 0 < amount <= 500 and evidence["tier"] < 2 and evidence["band"] < 2
    except (InvalidOperation, KeyError, TypeError):
        return None
    return {threshold: allowed and confidence >= value for threshold, value in (("085", 0.85), ("080", 0.80))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, nargs="+")
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    report = {"practice_runs": []}
    case_ids = set()
    for path in args.results:
        result = json.loads(path.read_text(encoding="utf-8-sig"))
        summary = result["summary"]
        cases = result.get("cases", [])
        if isinstance(cases, dict):
            cases = list(cases.values())
        for case in cases:
            if isinstance(case, dict):
                case_id = case.get("case_id", case.get("id"))
                if case_id:
                    case_ids.add(case_id)
        summary_keys = ("end_reasons", "handovers", "agent_errors", "reply_seconds", "tokens", "languages")
        report["practice_runs"].append({
            "file": path.name, "case_count": len(cases),
            **{key: summary[key] for key in summary_keys if key in summary},
        })
    if args.audit:
        eligible = Counter()
        for line in args.audit.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("case_id") not in case_ids or row.get("action") != "policy_check":
                continue
            comparison = paired_eligibility(row)
            if comparison is None:
                continue
            eligible["decisions"] += 1
            for threshold, passes in comparison.items():
                eligible["eligible_" + threshold] += int(passes)
        report["shadow_comparison"] = dict(eligible)
        report["shadow_comparison_limit"] = "Eligibility only. Victim protection and staff workload need measured outcomes."
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
