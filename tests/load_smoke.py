from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

def main():
    os.environ.pop("SSLKEYLOGFILE", None)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with TemporaryDirectory() as directory:
        env = os.environ | {"AGENT_PORT": str(port), "AGENT_HOST": "127.0.0.1",
                            "SIM_TOKEN": "load-fixture", "AGENT_STATE": directory}
        env.pop("SSLKEYLOGFILE", None)
        worker = subprocess.Popen([sys.executable, "-B", "src/agent.py"], cwd=ROOT, env=env)
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(30):
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Test agent did not start")

            def call(index):
                body = json.dumps({"case_id": f"load-{index}", "case_token": "load-fixture",
                                   "text": "I want a human", "turn": 1}).encode()
                request = urllib.request.Request(base + "/message", body, {
                    "Content-Type": "application/json", "X-Sim-Token": "load-fixture"})
                start = time.perf_counter()
                with urllib.request.urlopen(request, timeout=15) as response:
                    assert "handover" in json.load(response)
                return time.perf_counter() - start

            try:
                urllib.request.urlopen(base + "/policy", timeout=2)
                raise AssertionError("Unauthenticated request should be refused")
            except urllib.error.HTTPError as error:
                assert error.code == 401
            staff_attempt = urllib.request.Request(base + "/staff/review", b"{}", {
                "Content-Type": "application/json", "X-Sim-Token": "load-fixture"})
            try:
                urllib.request.urlopen(staff_attempt, timeout=2)
                raise AssertionError("The simulator token must not authorize staff review")
            except urllib.error.HTTPError as error:
                assert error.code == 403
            with ThreadPoolExecutor(max_workers=200) as executor:
                durations = sorted(executor.map(call, range(200)))
            verify = urllib.request.Request(base + "/audit/verify", headers={"X-Sim-Token": "load-fixture"})
            with urllib.request.urlopen(verify, timeout=5) as response:
                assert json.load(response)["ok"], "Audit chain failed after burst"
            audit_file = Path(directory) / "audit.jsonl"
            records = [json.loads(line) for line in audit_file.read_text(encoding="utf-8").splitlines()]
            assert sum(row["action"] == "handover" and row["policy_rule"] == "H-05" for row in records) == 200
            print(json.dumps({"requests": len(durations), "p95_seconds": round(durations[189], 3),
                              "max_seconds": round(durations[-1], 3)}))
        finally:
            worker.terminate()
            worker.wait(timeout=5)

if __name__ == "__main__":
    main()
