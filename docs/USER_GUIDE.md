# Student user guide

## Customer and staff views

1. Start the official simulator from the lecturer's folder. Copy `.env.example` to `.env` in the agent project. Set the same `SIM_TOKEN` as the simulator.
2. Run `start_agent.cmd` and leave it open. In [Setup](http://localhost:8100/setup), save `http://host.docker.internal:9001` and run the connection check. Expect policy v1.0 and an intact audit chain on a clean installation.
3. In [Chat tester](http://localhost:8100/chat), start a new case, read the first response and use the simulator's suggested verification details. A verified pending scam transfer can produce a Shadow hold proposal.
4. Open the case replay. The proposal state and actual hold are separate. An approved case can still miss the settlement window.
5. Open **Audit viewer** from the replay. Look for the decision's risk factors, policy rule, stage, confidence and outcome. Check that chain verification passes.

## Staff governance

Use a separate locally configured `STAFF_TOKEN` for agent review and stage overrides. The simulator's staff team still approves each Shadow or Approval payment proposal in its own console. A reviewer submits a confirmed decision to the agent only after reviewing the simulator record. A proposal rejection by itself does not identify a critical disagreement.

The agent begins in Shadow and never uses a customer message or model response as reviewer evidence. The agent can progress through Shadow, Approval and Autonomous for A-04 when Annex A6 review thresholds are satisfied. The review endpoint is currently wired for A-04. Emergency hold coverage is a separate open item. The simulator's staff kill switch reverts stage to Shadow and disables agent holds.

From Windows CMD, substitute a local reviewer credential and an actual case ID. Use placeholders in any shared documentation.

```cmd
curl.exe -X POST http://127.0.0.1:9001/staff/review -H "X-Staff-Token: %STAFF_TOKEN%" -H "Content-Type: application/json" -d "{\"case_id\":\"C00287\",\"action\":\"A-04\",\"agreed\":true,\"critical\":false}"
curl.exe -X POST http://127.0.0.1:9001/staff/override -H "X-Staff-Token: %STAFF_TOKEN%" -H "Content-Type: application/json" -d "{\"action\":\"A-04\",\"stage\":\"shadow\"}"
```

## Practice and audit links

Run `python run_cases.py --agent http://host.docker.internal:9001 --set practice1` and repeat with `practice2`. Review [practice evidence](PRACTICE.md) and the [CR-001 review](CR001.md). The official hidden set is available to the lecturer.
