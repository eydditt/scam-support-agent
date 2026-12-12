# Architecture and controls

```mermaid
flowchart TD
    S["SelamatPay simulator"] --> H["Token-authenticated HTTP"]
    H --> C["Case state and verification"]
    C --> E["Masked simulator evidence"]
    E --> P["Deterministic policy"]
    C --> M["Optional structured classifier"]
    M --> P
    P --> R["Staff proposal or handover"]
    P --> A["Hash-chained audit"]
    R --> U["Staff console"]
```

The simulated customer submits a chat through the simulator. The agent receives a case-specific token and starts step-up verification. Only after the simulator confirms verification does the agent request transaction evidence. A deterministic policy gate chooses handover or an A-04 proposal based on transaction state, verified amount, risk and confidence. The simulator manages reviewer roles and applies any approved proposal. Practice starts in Shadow. A separate staff credential authorizes reviewed outcomes and downward overrides. A-04 can advance only after the configured A6 evidence window.

The HTTP service requires the shared simulator token. Simulator case tools receive the case token. The agent keeps both tokens, the OTP and verification answers out of its audit. Case records contain pseudonymous transaction references, decision inputs, reason, tier, priority and result. The audit key is stored separately under the private state directory. Restrict access to the state directory and never publish the keys or logs. The independent chain verifies links and digests. A keyed checkpoint detects suffix truncation and full rehashing when the verifier has the local key and checkpoint.

By default all processing stays local. The optional model receives allowlisted event labels only. It receives no raw message, amount, OTP, email, payment identifier or case token. Configure it only for an approved endpoint and review data handling before switching to an external service. JSON outputs have schema and confidence checks, a short retry and handover on failure. Returned token usage is counted per request. The model does not choose actions.

The service accepts concurrent HTTP requests, limits active case work and serializes state per case. Tool and model failures hand over. The practice deployment uses a single process, and case sessions and duplicate-turn results are in memory. Review and override events are rebuilt from the audit at restart. Open chat sessions are in memory. Staff review currently requires an explicit authenticated submission; simulator approvals do not automatically become promotion evidence.
