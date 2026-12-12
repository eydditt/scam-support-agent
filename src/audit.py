import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import threading
import time

FIELDS = ("case_id", "time", "actor", "action", "evidence", "policy_rule",
          "policy_version", "model_version", "prompt_version", "stage",
          "confidence", "outcome", "prev_hash", "hash")
GENESIS = "0" * 64


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def first_broken_record(lines):
    previous = GENESIS
    for index, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
            if set(row) != set(FIELDS):
                return index
            digest = row.pop("hash")
            if row["prev_hash"] != previous or hashlib.sha256(canonical(row)).hexdigest() != digest:
                return index
            previous = digest
        except (ValueError, TypeError):
            return index
    return None


class AuditLog:
    def __init__(self, path):
        self.path = Path(path)
        self.anchor = self.path.with_suffix(".anchor")
        self.pending = self.anchor.with_suffix(".tmp")
        self.key_path = self.path.parent / "keys" / "audit.key"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.key_path.exists() and not self.path.exists():
            self.key_path.write_bytes(secrets.token_bytes(32))
        self.key = self.key_path.read_bytes()
        self.lock = threading.Lock()
        self.count = 0
        self.head = GENESIS
        lines = self._lines()
        if lines:
            self.count = len(lines)
            try:
                self.head = json.loads(lines[-1])["hash"]
            except (ValueError, KeyError):
                self.head = ""
        self._recover_checkpoint(lines)
        self.broken = self._verify(lines)
        self.signature = self._signature()

    def _lines(self):
        return self.path.read_text(encoding="utf-8").splitlines() if self.path.exists() else []

    def _signature(self):
        try:
            info = self.path.stat()
            return (info.st_size, info.st_mtime_ns)
        except FileNotFoundError:
            return None

    def _proof(self, count, head):
        return hmac.new(self.key, f"{count}:{head}".encode(), hashlib.sha256).hexdigest()

    def _commit_checkpoint(self):
        for delay in (0.01, 0.03, 0.09, 0.24, None):
            try:
                self.pending.replace(self.anchor)
                return
            except PermissionError:
                if delay is None:
                    raise
                time.sleep(delay)

    def _recover_checkpoint(self, lines):
        if not lines or not self.pending.is_file() or first_broken_record(lines) is not None:
            return
        head = json.loads(lines[-1])
        current = self.anchor.read_text(encoding="ascii") if self.anchor.exists() else ""
        previous = self._proof(len(lines) - 1, head["prev_hash"]) if len(lines) > 1 else ""
        expected = self._proof(len(lines), head["hash"])
        if hmac.compare_digest(current, previous) and hmac.compare_digest(
            self.pending.read_text(encoding="ascii"), expected
        ):
            self._commit_checkpoint()

    def _verify(self, lines):
        broken = first_broken_record(lines)
        if broken is not None:
            return broken
        if not self.anchor.exists():
            return 1 if lines else None
        if not hmac.compare_digest(self.anchor.read_text(encoding="ascii"), self._proof(len(lines), json.loads(lines[-1])["hash"] if lines else GENESIS)):
            return max(1, len(lines))
        return None

    def token(self, value):
        return hmac.new(self.key, ("identifier:" + str(value)).encode(), hashlib.sha256).hexdigest()[:24]

    def append(self, **record):
        with self.lock:
            if self.broken is not None or self._signature() != self.signature:
                raise OSError("audit integrity check failed")
            full = {field: record.get(field) for field in FIELDS}
            full["prev_hash"] = self.head
            del full["hash"]
            full["hash"] = hashlib.sha256(canonical(full)).hexdigest()
            try:
                with self.path.open("ab") as handle:
                    handle.write(canonical(full) + b"\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                self.pending.write_text(self._proof(self.count + 1, full["hash"]), encoding="ascii")
                self._commit_checkpoint()
            except OSError:
                self.broken = self.count + 1
                raise
            self.head = full["hash"]
            self.count += 1
            self.signature = self._signature()

    def verify(self):
        with self.lock:
            return self._verify(self._lines())

    def export(self, case_id=None):
        with self.lock:
            lines = self._lines()
        if case_id:
            lines = [line for line in lines if json.loads(line)["case_id"] == case_id]
        return "".join(line + "\n" for line in lines)
