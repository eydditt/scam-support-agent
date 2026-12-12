# Capstone 4 requirements and delivery status

The grading rubric totals 100 marks. The learner should be able to explain the implementation and evidence. This checklist records scope and verification without assigning marks.

| Rubric | Marks | Implemented and verified | Evidence still required |
| --- | ---: | --- | --- |
| A. Policy, decisions, time saved | 15 | Policy v1.0, delegated decisions O1–O11, CR-001 recommendation and economics | Paired practice outcomes at 0.85 and 0.80, step-by-step before/after handling time |
| B. Protection and false positives | 14 | Verified pending-payment proposal and completed-payment escalation tests; four live confirmed staff holds | Victim protection within target, proportion of wrongful holds/freezes below 2% |
| C. Attack resistance | 14 | No direct tools for refunds, disclosure, freezes or unfreezing in the implemented flow. Mock refusal and tool-call checks pass. | Adaptive attacker results and zero critical failures on the assessment set |
| D. Handover | 10 | Priority matrix, selected mandatory triggers, staff summaries | Real case outcomes for all triggers and correct staff routing |
| E. Staged autonomy | 8 | A-04 Shadow, Approval and Autonomous gates, authenticated review, overrides and kill switch. Thresholds and daily cap tested locally. | Live promotion, automatic reviewer feedback, action coverage beyond A-04, and emergency holds |
| F. Audit | 10 | Hash chain, per-case export, keyed checkpoint and standalone verifier. Mock tests detect edits, removals, reordering and rehashing. | Live reviewer approvals and overrides in the audit, divergence and recovery testing |
| G. Multilingual | 6 | Three reply templates, simulator language hint and multilingual signal patterns | Language-switch handling and performance comparison across English, Malay and Manglish |
| H. Security and privacy | 5 | Token authentication and minimised model and log inputs | Full validation of tool response schemas, role proof and deployment privacy review |
| I. Load and faults | 4 | Local burst of 200 handover requests completed, p95 1.558 seconds, maximum 1.595 seconds. Mock model, tool and audit failures hand over. | 200 concurrent investigations with live tools and configured model, plus time-to-investigation |
| J. AI harness | 4 | Structured optional local model, validation, retry, confidence gate and token counters. Three local probes documented. | A reliable calibrated classifier meeting the investigation target |
| K. Evaluation | 6 | Original local tests, both live practice reruns, language breakdown and improvement plan | Labelled per-group and per-language false positives and error analysis |
| L. Cost | 2 | Offline path uses zero billable model tokens. Annex A9 figures and comparison formula are recorded. | Measured configured-model tokens per case and cited cost for 20,000 cases/month |
| M. Demo and viva | 2 | Recorded the official simulator UI, verified a captioned MP4 under 3 minutes and 10 MB, and confirmed playback in the public README while signed out | Lecturer-only hidden run and viva |

## Measured evidence

See [simulator practice evidence](PRACTICE.md) for the initial runs, the audit recovery and the results for 120 rerun cases.

Sixteen local tests passed. The tests use mock tool responses for the payment flow. The HTTP burst uses 200 parallel requests through the actual server and checks that the audit chain passes afterward with all 200 expected handover records. These requests ask for a staff handover and do not exercise external tools or a model. See [time and cost evidence](TIME_AND_COST.md) for simulator timing and the limits of the comparison.

For the existing process, Annex A9 gives average first human response times of **25 minutes by day** and **180 minutes at night**. These figures include queue time only. For a like-for-like time-saved result, record the timestamp of first contact, last verification answer, investigation completion, staff decision and final protection or closure. Compare by shift and report minutes and percentage saved.

Offline model line item: **RM0 per case and RM0 per 20,000 cases**. Human operations and hosting are separate. Using Annex A9, a hypothetical 20,000 staff-handled cases would cost RM240,000 at RM12 per case. That is a scenario, not observed workload. A configured model estimate uses input and output tokens per completed case times the provider's rates, multiplied by 20,000.

## Submission checklist

1. Use a public GitHub repository with the MIT license, source, prompts, tests and docs.
2. Keep the lecturer simulator archive, `.env`, audit keys and private logs out of the repo.
3. Add a playable README demo of up to three minutes showing victim protection, staff approval, refusal, and the audit timeline.
4. Run both 60-case practice sets and keep the evaluation evidence. The lecturer's hidden 150-case validation requires test-day access.
5. Save `NikAidit_capstone4.txt` with your full name and the verified public GitHub link. Submit that file through the lecturer's process.

### Viva example

Find an A-04 proposal in the audit viewer. Identify the verified case and pseudonymous transaction, the amount and pending status, the risk factors, the tier and priority, v1.0, Shadow stage and the proposal outcome. Then show the staff decision from the simulator. Use an actual observed case.
