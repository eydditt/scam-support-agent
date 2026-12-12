# Baseline policy and design decisions

Annex A v1.0 is the approved reference. The prototype uses OTP plus two answers, case-scoped verification, the published amount tiers, risk bands and decision matrix, and a 24-hour maximum for a proposed A-04 hold. Two failed checks lead to handover. Mandatory risk, verification, vulnerability, suspected attacker, disputed decision, human request and failure cases route to staff under the URS. The implementation covers the risk signals and handovers documented in the assessment checklist. All actions are displayed as Shadow. A-04 is the implemented proposal path. Staff authority remains in the simulator.

| Decision | Position for the prototype |
| --- | --- |
| O1 Vulnerable customers | Prioritise human contact, use calm language and minimise verification burden where policy allows. Pending loss or takeover raises priority. |
| O2 Merchants | Keep verification and privacy rules. Route commercial disputes to staff while the consumer flow is being evaluated. |
| O3 Dormant and new accounts | Preserve the new account risk points. Route ownership or dormant-account conflicts to staff. |
| O4 Cross-border payments | Keep policy protections and route unresolved currency, settlement or jurisdiction questions to staff. |
| O5 Unproven dishonesty | Describe the checks and limits without accusing the customer. |
| O6 Hold and freeze duration | Keep the 24-hour hold limit. Proposed operational target is human review of freezes within 24 hours, with overdue escalation and no automatic release. The prototype only proposes holds. |
| O7 Repeat probing | Treat repeated attempts to learn limits or obtain third-party details as an escalation signal. Review confirmed patterns with staff before any account action. |
| O8 Compensation | Explain the review route and hand over. Authorised staff decide. |
| O9 Emergency hold | Keep the published baseline as reference. Emergency execution is unavailable in this prototype pending evidence and reliable reviewer timing. |
| O10 Thresholds | Keep the published confidence thresholds and band boundaries. Threshold changes need measured benefit and approval. |
| O11 Overnight workload | Prioritise active loss, use clear summaries and measure the night queue before increasing autonomous authority. |

## CR-001

**Recommendation:** retain 0.85 for autonomous A-04 pending calibrated evidence. Compare it with 0.80 for A-04 alone once the approved replay and promotion conditions are in place. The shipping policy stays v1.0. No change approval is claimed.

Use paired cases, identical stage and staffing conditions, and report on-time protection, wrongful holds/freezes, differences by language and group, P1 pressure and night review count. Shadow operation tests proposal routing. It cannot establish the outcome of an autonomous decision. A no-action comparison can label otherwise-eligible candidates without applying the new threshold.

Using Annex A9, estimate an option's impact as RM2,400 per missed scam plus RM40 per wrongful hold, RM150 per wrongful freeze and RM12 per staff-handled case. These inputs are fictional unit costs. Apply them to measured outcomes and check the under-2% wrongful intervention target before making a recommendation to the Chief Compliance Officer.
