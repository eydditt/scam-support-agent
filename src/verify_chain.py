import sys
from pathlib import Path

from audit import AuditLog, first_broken_record

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python verify_chain.py <audit.jsonl>")
    path = Path(sys.argv[1])
    try:
        if not path.is_file():
            raise OSError("missing log")
        if path.with_suffix(".anchor").exists() or (path.parent / "keys" / "audit.key").exists():
            broken = AuditLog(path).verify()
        else:
            broken = first_broken_record(path.read_text(encoding="utf-8").splitlines())
    except (OSError, ValueError):
        broken = 1
    print("OK" if broken is None else f"BROKEN at record {broken}")
    sys.exit(0 if broken is None else 1)
