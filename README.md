# SelamatPay Scam Support Agent

A Python support agent for the fictional SelamatPay e-wallet. It verifies simulated customers, investigates suspected scams and sends eligible temporary-hold proposals to staff.

**Author:** Nik Aidit Amyrul

## What works

- Three-language chat templates, simulator verification, masked investigation, risk scoring and priority handover.
- A-04 Shadow proposals, staff review, staged promotion and demotion, and an authenticated kill switch.
- Replayable audit records with a SHA-256 chain, private HMAC checkpoint and command-line verifier.
- A structured classifier interface for an local Ollama or OpenAI-compatible model. The local default uses deterministic rules and spends zero model tokens.

See the [assessment checklist](docs/ASSESSMENT.md), [policy decisions](docs/POLICY.md), [design and architecture](docs/DESIGN.md), and [student user guide](docs/USER_GUIDE.md) for implementation and operation.

## Run locally on Windows

1. Install Python 3.10+ and Docker Desktop. Start the lecturer's separate simulator with its `system_start.bat`.
2. Copy `.env.example` to `.env` in this project and set `SIM_TOKEN` to the value shown on the simulator Setup page. Keep that file private.
3. Double-click `start_agent.cmd` and leave its window open. If an old starter is using port 9001, close the old starter first.
4. Open [Setup](http://localhost:8100/setup), save `http://host.docker.internal:9001` and click **Run connection check**.
5. In **Chat tester**, start an English `victim_pending` case. Send the simulator's prefilled verification response. Check **Staff console** for the proposal and **Audit viewer** for the reason. Use a fresh chat after restarting the agent.

```cmd
python -B -m unittest discover -s tests -v
python -B tests\load_smoke.py
python src\verify_chain.py state\audit.jsonl
python run_cases.py --agent http://host.docker.internal:9001 --set practice1
python run_cases.py --agent http://host.docker.internal:9001 --set practice2
```

If Python inherits an OS TLS key-log setting and the case runner fails during import, run `set "SSLKEYLOGFILE="` in that Command Prompt before retrying.

## Evidence

Across 120 student practice cases, the simulator reported zero agent errors. Staff approved 30 of 38 proposals and four approved cases had a confirmed successful hold. Both audit checks passed. See [practice results](docs/PRACTICE.md), [CR-001 comparison](docs/CR001.md), and [time and cost](docs/TIME_AND_COST.md).

The optional model is kept off by default. To test an approved local Ollama model, set `MODEL_URL=http://127.0.0.1:11434/api/chat` and the installed `MODEL_NAME` in the agent's private configuration. On this computer the model experiment missed the time target in two of three probes. The rules path is the reproducible practice configuration.

## Demo video

The captioned video records the simulator's verified victim case, staff approval, successful hold, attacker refusal and audit timeline.

https://github.com/user-attachments/assets/5539af5f-8549-4ba8-9972-19e34a1e9bd5

## Improvement plan

First, collect more reviewed cases through the authenticated feedback interface and measure Shadow agreement by action, language and shift. Next, calibrate confidence on representative conversations and check why customers fail verification. Make overnight P1 routing and staff coverage improvements before introducing autonomous payment actions. This needs fraud operations, the simulator owner and Compliance. Controls must handle delayed decisions and distinguish reviewer mistakes from agent mistakes.

## AI assistance

ChatGPT Codex assisted with implementation, tests and documentation. Review the source and test evidence before the viva.

## License

[MIT](LICENSE).
