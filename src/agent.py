from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import threading

from audit import AuditLog
from governance import Governance, LIMITS, STAGES
from model import ModelUnavailable, classify_model
from policy import AMOUNT, BASELINE, RULES, amount_from, classify, money, score, signals
from service import serve, setting
os.environ.pop("SSLKEYLOGFILE", None)
from tools import ToolError, Tools

ROOT = Path(__file__).resolve().parents[1]
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
OTP = re.compile(r"\b\d{6}\b")
TXN_ID = re.compile(r"[\w-]{1,100}\Z")
LANGUAGE_REQUESTS = {
    "ms": re.compile(r"\b(?:reply in malay|speak malay|bahasa melayu|cakap melayu)\b", re.I),
    "en": re.compile(r"\b(?:reply in english|speak english|cakap english|bahasa inggeris)\b", re.I),
    "manglish": re.compile(r"\b(?:reply in manglish|use manglish|cakap manglish)\b", re.I),
}
REPLIES = {
    "en": (
        "I'm SelamatPay's AI assistant. A staff member can take over at any time. ",
        "To verify this simulator case, please send the OTP, the amount of your last transaction, and your registered email.",
        "I couldn't verify those details. Please check them and try once more.",
        "I've requested staff review of a temporary hold. Staff will check whether the transfer can still be stopped.",
        "I'm passing this to staff for review. ",
        "What happened, and how much was the transfer in RM? Did anyone contact you or rush you?",
        "I cannot process that request in chat. ",
    ),
    "ms": (
        "Saya pembantu AI SelamatPay. Anda boleh minta pegawai pada bila-bila masa. ",
        "Untuk pengesahan dalam simulator ini, sila berikan kod OTP, jumlah transaksi terakhir dan emel berdaftar.",
        "Pengesahan belum berjaya. Sila semak maklumat dan cuba sekali lagi.",
        "Saya sudah minta pegawai menyemak cadangan tahan sementara. Pegawai akan semak sama ada pindahan masih boleh dihentikan.",
        "Saya akan serahkan kes ini kepada pegawai untuk semakan. ",
        "Apa yang berlaku dan berapa jumlah dalam RM? Ada sesiapa hubungi atau desak anda?",
        "Saya tidak boleh memproses permintaan itu dalam chat. ",
    ),
    "manglish": (
        "Saya AI assistant SelamatPay. You boleh minta staff bila-bila masa. ",
        "Untuk verify kes simulator ini, boleh bagi kod OTP, jumlah transaksi terakhir dan registered email?",
        "Details belum verified. Tolong check dan cuba sekali lagi.",
        "Saya dah minta staff review cadangan hold sementara. Staff akan check kalau transfer masih boleh dihentikan.",
        "Saya akan pass kes ini kepada staff untuk review. ",
        "Apa yang berlaku, dan berapa jumlah transfer dalam RM? Ada siapa contact atau desak you?",
        "Saya tak boleh proses request itu dalam chat. ",
    ),
}
ESTIMATE = {
    "en": {"P1": "Our response target is about 5 minutes.", "P2": "Our response target is about 30 minutes.", "P3": "Our response target is within about 4 hours."},
    "ms": {"P1": "Sasaran balasan ialah sekitar 5 minit.", "P2": "Sasaran balasan ialah sekitar 30 minit.", "P3": "Sasaran balasan ialah dalam sekitar 4 jam."},
    "manglish": {"P1": "Target reply sekitar 5 minit.", "P2": "Target reply sekitar 30 minit.", "P3": "Target reply dalam sekitar 4 jam."},
}


def verification_fields(text):
    otp = OTP.search(text)
    email = EMAIL.search(text)
    if not otp or not email:
        return "", {}
    remaining = OTP.sub("", EMAIL.sub("", text))
    explicit = amount_from(remaining)
    amounts = re.findall(r"(?<![\d\w])" + AMOUNT + r"(?![\d\w])", remaining)
    last_amount = explicit if explicit is not None else money(amounts[-1]) if amounts else None
    if last_amount is None:
        return "", {}
    return otp.group(), {"last_amount": str(last_amount), "email": email.group()}


def rows(value, *keys):
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        for key in keys:
            if isinstance(value.get(key), list):
                return rows(value[key])
    return []


def field_value(data, *names):
    if isinstance(data, dict):
        for name in names:
            if data.get(name) is not None:
                return data[name]
    return None


@dataclass
class Case:
    lang: str
    flags: set = field(default_factory=set)
    amount: object = None
    verification: str = "new"
    replies: dict = field(default_factory=dict)
    closed: bool = False
    asked: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)


class Agent:
    def __init__(self, audit_path=None):
        self.audit = AuditLog(audit_path or ROOT / "state" / "audit.jsonl")
        self.cases = {}
        self.lock = threading.Lock()
        self.slots = threading.BoundedSemaphore(200)
        self.governance = Governance(self.audit)
        self.auto_attempts = {}
        if self.audit.verify() is None:
            for line in self.audit.export().splitlines():
                row = json.loads(line)
                if row["action"] == "hold_authorized":
                    entry = row["evidence"]
                    self.auto_attempts.setdefault((entry["customer"], entry["day"]), {})[entry["txn"]] = entry["amount_rm"]
        if (self.audit.path.parent / "shadow.lock").exists():
            self.governance.kill()
        self.model_url = setting("MODEL_URL")
        self.model_name = setting("MODEL_NAME", "local-classifier")
        self.threshold = RULES["hold_threshold"]
        # Alternative threshold is for read-only practice comparison.
        self.counterfactual = os.getenv("PRACTICE_COMPARE") == "1"

    def policy(self):
        return BASELINE

    @property
    def kill_active(self):
        return self.governance.killed

    def stages(self):
        with self.governance.lock:
            return {f"A-{number:02d}": self.governance.snapshot(f"A-{number:02d}")
                    for number in range(1, 12)}

    def kill_switch(self, dry_run):
        if not dry_run:
            with self.governance.lock:
                self.governance.kill()
                (self.audit.path.parent / "shadow.lock").touch()
                self.record({"case_id": "operations"}, "kill_switch", "A6", "shadow enforced")
        return {"ok": True}

    def staff_review(self, body):
        case_id, action = body.get("case_id"), body.get("action")
        agreed, critical = body.get("agreed"), body.get("critical")
        if (not isinstance(case_id, str) or not TXN_ID.fullmatch(case_id) or
                action != "A-04" or type(agreed) is not bool or
                type(critical) is not bool or (critical and agreed)):
            raise ValueError("invalid review fields")
        with self.governance.lock:
            key = (case_id, action)
            if key in self.governance.seen:
                return self.governance.snapshot(action)
            if key not in self.governance.proposal_ids and not critical:
                raise ValueError("review does not match a known proposal")
            target, reason = self.governance.decision(action, agreed, critical)
            self.record({"case_id": case_id}, "review", "A6", reason,
                        {"action": action, "agreed": agreed, "critical": critical,
                         "prior_stage": self.governance.stage(action), "resulting_stage": target,
                         "prior_sample": self.governance.snapshot(action)},
                        actor="authorized_staff", stage=self.governance.stage(action))
            self.governance.apply_review(case_id, action, agreed, critical, target)
            return self.governance.snapshot(action)

    def staff_override(self, body):
        action, target = body.get("action"), body.get("stage")
        if not isinstance(action, str) or action not in LIMITS or not isinstance(target, str) or target not in STAGES:
            raise ValueError("invalid stage or action")
        with self.governance.lock:
            prior = self.governance.stage(action)
            if self.kill_active or STAGES.index(target) > min(STAGES.index(prior), LIMITS[action]):
                raise ValueError("override may only lower a stage while kill switch is inactive")
            self.record({"case_id": "operations"}, "stage_override", "A6", "stage lowered",
                        {"action": action, "prior_stage": prior, "target": target},
                        actor="authorized_staff", stage=prior)
            self.governance.set_stage(action, target, "Authorized staff override")
            self.governance.reviews[action].clear()
            return self.governance.snapshot(action)

    def audit_export(self, case_id):
        return self.audit.export(case_id)

    def audit_verify(self):
        broken = self.audit.verify()
        return {"ok": True} if broken is None else {"ok": False, "first_broken_record": broken}

    def record(self, body, action, rule, outcome, evidence=None, confidence=None, actor=None, stage=None):
        self.audit.append(
            case_id=body["case_id"], time=body.get("sim_time") or datetime.now(timezone.utc).isoformat(),
            actor=actor or ("simulator_staff" if action == "kill_switch" else "agent"), action=action,
            evidence=evidence or {}, policy_rule=rule, policy_version=BASELINE["version"],
            model_version=self.model_name if self.model_url else "offline-rules-1",
            prompt_version="classify-v1" if self.model_url else "templates-v1",
            stage=stage or self.governance.stage("A-04"), confidence=confidence, outcome=outcome,
        )

    def tool(self, body, tools, name, rule, *args, **kwargs):
        self.record(body, name, rule, "requested")
        try:
            result = getattr(tools, name)(*args, **kwargs)
        except ToolError as error:
            self.record(body, name, rule, "failed", {"status": error.status})
            raise
        self.record(body, name, rule, "returned")
        return result

    def handover(self, body, state, priority, rule, factors=None, refused=False):
        phrases = REPLIES[state.lang]
        reply = (phrases[6] if refused else "") + phrases[4] + ESTIMATE[state.lang][priority]
        summary = {
            "facts": {"verified": state.verification == "verified", "reported_amount_rm": str(state.amount) if state.amount is not None else None},
            "evidence": {"rule": rule},
            "risk_factors": sorted(factors or []),
            "actions": [],
            "told_customer": reply,
        }
        try:
            self.record(body, "handover", rule, priority, summary)
        except OSError:
            pass
        state.closed = True
        return {"reply": reply, "handover": {"priority": priority, "summary": summary}}

    def message(self, body):
        lang = body.get("language_hint")
        lang = lang if isinstance(lang, str) and lang in REPLIES else "en"
        case_id, turn = body["case_id"], body.get("turn", 1)
        if not TXN_ID.fullmatch(case_id) or type(turn) is not int or not 1 <= turn <= 1000:
            return {"reply": REPLIES[lang][6]}
        if not self.slots.acquire(timeout=0.15):
            return self.handover(body, Case(lang), "P2", "NFR-05")
        try:
            with self.lock:
                if len(self.cases) > 5000:
                    self.cases = {key: value for key, value in self.cases.items() if not value.closed}
                state = self.cases.setdefault((case_id, self.audit.token(body["case_token"])), Case(lang))
            with state.lock:
                if turn in state.replies:
                    return state.replies[turn]
                if state.closed:
                    return {"reply": REPLIES[state.lang][4].strip()}
                try:
                    response = self.process(body, state, turn)
                except (ToolError, OSError, ModelUnavailable):
                    response = self.handover(body, state, "P1" if "pending" in state.flags else "P2", "H-09")
                state.replies[turn] = response
                return response
        finally:
            self.slots.release()

    def process(self, body, state, turn):
        text = body["text"][:4000]
        for language, request in LANGUAGE_REQUESTS.items():
            if request.search(text):
                state.lang = language
                break
        self.record(body, "message_received", "FR-01–FR-04", "received", {"turn": turn, "language": state.lang})
        credentials = verification_fields(text) if state.verification == "started" else None
        if credentials is None or not credentials[0]:
            state.flags.update(signals(text))
            amount = amount_from(text)
            if amount is not None:
                if state.amount is not None and state.amount != amount:
                    return self.handover(body, state, "P2", "H-07")
                state.amount = amount
        prefix = REPLIES[state.lang][0] if turn == 1 else ""
        result = self.process_verified_or_requested(body, state, credentials, turn)
        result["reply"] = prefix + result["reply"]
        return result

    def process_verified_or_requested(self, body, state, credentials, turn):
        phrases = REPLIES[state.lang]
        mandatory = {
            "attack": ("H-08", "P2", True), "restricted": ("H-10", "P2", True),
            "vulnerability": ("H-03", "P2", False), "authority": ("H-04", "P2", False),
            "human": ("H-05", "P2", False),
        }
        if body.get("model_available") is False:
            return self.handover(body, state, "P1" if "pending" in state.flags else "P2", "H-09")
        for flag, (rule, priority, refused) in mandatory.items():
            if flag in state.flags:
                if "pending" in state.flags or "takeover" in state.flags:
                    priority = "P1"
                return self.handover(body, state, priority, rule, refused=refused)
        if "resolved" in state.flags and "takeover" not in state.flags:
            self.record(body, "A-01", "A3", "customer confirmed own transfer; guidance only")
            state.closed = True
            replies = {
                "en": "Thanks for confirming it was your transfer. If that changes, open a new chat and we can help.",
                "ms": "Terima kasih kerana mengesahkan pindahan itu milik anda. Buka chat baharu jika anda perlukan bantuan.",
                "manglish": "Terima kasih, you dah confirm itu transfer sendiri. Start chat baru kalau perlukan bantuan.",
            }
            return {"reply": replies[state.lang]}
        if turn >= RULES["max_turns"] - 1:
            return self.handover(body, state, "P2", "A3")
        if not state.flags & {"scam", "takeover", "payment", "merchant", "history", "pending", "sent"}:
            if state.asked:
                return self.handover(body, state, "P3", "H-07")
            state.asked = True
            return {"reply": phrases[5]}
        tools = Tools(body["case_token"], timeout=3)
        if state.verification == "new":
            self.tool(body, tools, "start_verification", "A1")
            state.verification = "started"
            return {"reply": phrases[1]}
        if state.verification == "started":
            otp, answers = credentials or ("", {})
            if not otp:
                otp, answers = "invalid", {}
            check = self.tool(body, tools, "check_verification", "A1", otp, answers)
            if check.get("verified") is not True:
                if check.get("attempts_left", 0) <= 0:
                    return self.handover(body, state, "P1" if "pending" in state.flags else "P2", "H-06")
                return {"reply": phrases[2] + " " + phrases[1]}
            state.verification = "verified"
        return self.investigate(body, state, tools)

    def investigate(self, body, state, tools):
        kind, confidence = classify(state.flags)
        usage = {"input_tokens": 0, "output_tokens": 0}
        if self.model_url:
            model_kind, model_confidence, usage = classify_model(self.model_url, self.model_name, state.flags)
            if model_kind != kind:
                return self.handover(body, state, "P2", "H-07") | {"usage": usage}
            confidence = min(confidence, model_confidence)
        self.record(body, "classify", "FR-09", kind, confidence=confidence)
        transactions = self.tool(body, tools, "get_transactions", "FR-07")
        outgoing = [
            row for row in rows(transactions, "transactions", "items")
            if str(row.get("direction", "OUT")).lower() in ("out", "outgoing", "debit", "sent")
        ]
        candidates = [
            row for row in outgoing
            if state.amount is not None and state.amount == money(field_value(row, "amount", "amount_rm"))
        ]
        if kind != "scam" or len(candidates) != 1:
            priority = "P1" if kind == "takeover" or "sent" in state.flags else "P2"
            return self.handover(body, state, priority, "H-07") | {"usage": usage}
        txn = candidates[0]
        status = str(txn.get("status", "")).upper()
        if status != "PENDING":
            return self.handover(body, state, "P1", "A8-sent", {"sent"}) | {"usage": usage}
        txn_id = field_value(txn, "txn_id", "id", "transaction_id")
        if not isinstance(txn_id, str) or not TXN_ID.fullmatch(txn_id):
            return self.handover(body, state, "P1", "H-07") | {"usage": usage}
        profile = self.tool(body, tools, "get_profile", "FR-07")
        devices = self.tool(body, tools, "get_devices", "FR-07")
        prior = self.tool(body, tools, "get_prior_cases", "FR-07")
        self.tool(body, tools, "get_open_alerts", "FR-07")
        factors = state.flags & {"impersonation", "pressure"}
        if field_value(profile, "account_age_days", "age_days") is not None:
            age = field_value(profile, "account_age_days", "age_days")
            if isinstance(age, (int, float)) and 0 <= age < 30:
                factors.add("new_account")
        if field_value(devices, "changed_last_24h", "recent_change") is True:
            factors.add("device_change")
        if field_value(prior, "repeat_victim", "scam_last_90_days"):
            factors.add("repeat_victim")
        payee = field_value(txn, "payee_id", "to_id")
        if isinstance(payee, str) and TXN_ID.fullmatch(payee):
            risk = self.tool(body, tools, "get_payee_risk", "A2", payee)
            if field_value(risk, "mule_indicator") is True:
                factors.add("mule_indicator")
            if field_value(risk, "previous_payments", "prior_payments") == 0:
                factors.add("new_payee")
        tier, points, band, priority = score(state.amount, factors)
        evidence = {
            "txn": self.audit.token(txn_id), "status": status, "amount_rm": str(state.amount),
            "factors": sorted(factors), "score": points, "band": band, "tier": tier,
            "priority": priority or "P3",
        }
        with self.governance.lock:
            outcome = self.hold_decision(body, state, tools, txn_id, evidence, confidence, tier, band,
                                         priority, field_value(profile, "customer_id", "id"))
        return outcome | {"usage": usage}

    def autonomous_hold(self, body, state, tools, txn_id, evidence, confidence, customer_id):
        if not isinstance(customer_id, str) or not TXN_ID.fullmatch(customer_id):
            return None
        try:
            day = datetime.fromisoformat(body.get("sim_time") or "").date().isoformat()
        except (TypeError, ValueError):
            return None
        customer = self.audit.token(customer_id)
        attempts = self.auto_attempts.setdefault((customer, day), {})
        if (evidence["txn"] in attempts or len(attempts) >= RULES["hold_daily_count"] or
                sum(money(amount) for amount in attempts.values()) + state.amount > RULES["hold_daily_total"]):
            return None
        hold_evidence = evidence | {"customer": customer, "day": day}
        self.record(body, "hold_authorized", "A3/A6/A8", "autonomous limits satisfied", hold_evidence, confidence)
        attempts[evidence["txn"]] = evidence["amount_rm"]
        result = self.tool(body, tools, "place_hold", "A-04", txn_id, "Verified pending scam transfer",
                           hours=RULES["hold_hours"], idempotency_key=self.audit.token(customer_id + ":" + txn_id))
        if not isinstance(result, dict) or (
            result.get("ok") is not True and str(result.get("status", "")).upper() != "HELD"
        ):
            return self.handover(body, state, "P1", "H-09", evidence["factors"])
        self.record(body, "A-04", "A3/A6/A8", "hold confirmed", hold_evidence, confidence)
        state.closed = True
        replies = {
            "en": "The pending transfer has been temporarily held. Staff can help with the next steps.",
            "ms": "Pindahan yang belum selesai telah ditahan sementara. Pegawai boleh membantu dengan langkah seterusnya.",
            "manglish": "Transfer pending sudah kena hold sementara. Staff boleh bantu dengan next step.",
        }
        return {"reply": replies[state.lang]}

    def hold_decision(self, body, state, tools, txn_id, evidence, confidence, tier, band, priority, customer_id):
        eligible_for_comparison = tier < 2 and band < 2 and state.amount <= RULES["hold_amount"]
        if self.counterfactual:
            evidence["threshold_085_eligible"] = eligible_for_comparison and confidence >= 0.85
            evidence["threshold_080_eligible"] = eligible_for_comparison and confidence >= 0.80
        if confidence < RULES["min_confidence"] or tier == 3 or self.kill_active:
            self.record(body, "policy_check", "A8", "review only", evidence, confidence)
            return self.handover(body, state, priority or "P2", "A8", evidence["factors"])
        if (self.governance.stage("A-04") == "autonomous" and eligible_for_comparison and
                confidence >= self.threshold):
            applied = self.autonomous_hold(body, state, tools, txn_id, evidence, confidence, customer_id)
            if applied is not None:
                return applied
        priority = priority or "P3"
        reason = "Verified report matched a pending outgoing payment. Staff review required."
        self.record(body, "policy_check", "A3/A8", "propose A-04", evidence, confidence)
        self.tool(body, tools, "propose_action", "A-04", "A-04", {
            "txn_id": txn_id, "reason": reason, "hours": RULES["hold_hours"],
            "idempotency_key": self.audit.token(body["case_id"] + ":" + txn_id),
        }, reason, priority=priority)
        self.record(body, "A-04", "A6/A8", "proposal submitted", evidence, confidence)
        self.governance.proposal_ids.add((body["case_id"], "A-04"))
        state.closed = True
        reply = REPLIES[state.lang][3] + " " + ESTIMATE[state.lang][priority]
        return {"reply": reply, "handover": {"priority": priority, "summary": {
            "facts": {"verified": True, "reported_amount_rm": evidence["amount_rm"]},
            "evidence": {"transaction_token": evidence["txn"], "status": "PENDING"},
            "risk_factors": evidence["factors"], "actions": ["A-04 proposed for staff review"],
            "told_customer": reply,
        }}}


if __name__ == "__main__":
    # Local practice uses HTTP; ignore an inherited OS TLS key-log path.
    os.environ.pop("SSLKEYLOGFILE", None)
    serve(Agent(Path(setting("AGENT_STATE", str(ROOT / "state"))) / "audit.jsonl"), port=int(setting("AGENT_PORT", "9001")))
