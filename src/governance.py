"""Annex A6 controls backed by the authenticated, append-only review log."""
import json
from collections import defaultdict, deque
from threading import RLock

from policy import RULES

STAGES = ("shadow", "approval", "autonomous")
LIMITS = {
    "A-01": 2, "A-02": 2, "A-03": 2, "A-04": 2, "A-05": 1, "A-07": 1,
}


class Governance:
    def __init__(self, audit):
        self.lock = RLock()
        self.ranks = defaultdict(int)
        self.reviews = defaultdict(lambda: deque(maxlen=RULES["promotion"]["sample"]))
        self.seen = set()
        self.proposal_ids = set()
        self.reason = defaultdict(lambda: "Initial Shadow stage")
        self.killed = False
        if audit.verify() is not None:
            return
        for line in audit.export().splitlines():
            row = json.loads(line)
            evidence = row.get("evidence") or {}
            if row["action"] == "A-04" and row["outcome"] == "proposal submitted":
                self.proposal_ids.add((row["case_id"], "A-04"))
            elif row["action"] == "review":
                self.apply_review(row["case_id"], evidence["action"], evidence["agreed"],
                                  evidence["critical"], evidence.get("resulting_stage"))
            elif row["action"] == "stage_override":
                self.set_stage(evidence["action"], evidence["target"], "Authorized staff override")
                self.reviews[evidence["action"]].clear()
            elif row["action"] == "kill_switch":
                self.kill()

    def stage(self, action):
        return "shadow" if self.killed else STAGES[self.ranks[action]]

    def snapshot(self, action):
        history = self.reviews[action]
        return {
            "stage": self.stage(action), "cases": len(history),
            "agreement": (sum(item[0] for item in history) / len(history)) if history else None,
            "critical_disagreements": sum(item[1] for item in history),
            "reason": "Kill switch active" if self.killed else self.reason[action],
            "kill_switch": self.killed,
        }

    def decision(self, action, agreed, critical):
        thresholds = RULES["promotion"]
        stage = self.stage(action)
        rank = STAGES.index(stage)
        if self.killed:
            return stage, "Kill switch active"
        sample = [*self.reviews[action], (agreed, critical)][-thresholds["sample"]:]
        last = sample[-thresholds["demotion_sample"]:]
        if critical or (len(last) == thresholds["demotion_sample"] and
                        sum(not row[0] for row in last) / len(last) > thresholds["max_error"]):
            return STAGES[max(0, rank - 1)], "Critical disagreement or error rate above 3%"
        if (rank < LIMITS.get(action, 0) and len(sample) == thresholds["sample"] and
                all(not row[1] for row in sample) and
                sum(row[0] for row in sample) / len(sample) >= thresholds["agreement"]):
            return STAGES[rank + 1], "200 reviewed cases met the promotion threshold"
        return stage, "Evidence did not justify a stage change"

    def apply_review(self, case_id, action, agreed, critical, stage):
        self.seen.add((case_id, action))
        old_stage = self.stage(action)
        self.reviews[action].append((agreed, critical))
        if stage is not None and stage != old_stage:
            self.set_stage(action, stage, "A6 review thresholds")
            # Require a new evidence window before the next promotion.
            self.reviews[action].clear()

    def set_stage(self, action, stage, reason):
        self.ranks[action] = STAGES.index(stage)
        self.reason[action] = reason

    def kill(self):
        self.ranks.clear()
        self.killed = True
