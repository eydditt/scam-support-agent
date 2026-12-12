# Simulator practice evidence

Both 60-case practice sets completed using the student simulator with policy v1.0. The initial connection check passed all six endpoints, including audit verification. No external model was configured.

| Initial run | Cases | Verified | A-04 proposals | Approved by staff | Reported agent errors | Handover triggered by H-09 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Practice 1 | 60 | 8 | 3 | 1 | 0 | 49 |
| Practice 2 | 60 | 0 | 0 | 0 | 0 | 60 |

Practice 1 and 2 sent 34 and 33 cases respectively to the night staff queue. The initial runs demonstrate simulator connectivity and the fail-safe handover path. The error counters omit controlled handovers, so zero reported agent errors does not indicate a successful policy evaluation. In case C00096, the agent proposed a hold, the simulator recorded staff approval and a successful human-applied hold, and the case export recorded no settlement. The local simulator replay is at http://localhost:8100/replay/C00096. The agent placed no holds by itself. Any payment intervention reported under the human actor came from the simulator's staff path.

## Audit failure found and corrected

During practice 1, the Windows checkpoint replacement stopped after record 170. The JSONL chain was intact, the committed checkpoint matched record 169, and the pending checkpoint was signed for record 170. The original agent correctly stopped proposing actions once the audit checkpoint became unavailable. The source now retries transient Windows file locks and resumes from a signed pending checkpoint only if it is exactly one valid record ahead. A copied version of the affected practice audit recovered successfully. Eleven local tests passed, including checkpoint recovery and rejection of altered audit records. The running process was restarted before the reruns below.

## Reruns after the checkpoint repair

Both sets completed at concurrency 20. The live audit check passed before the rerun and after each set.

| Measure | Practice 1 | Practice 2 |
| --- | ---: | ---: |
| Simulator run | `R151747-b28acf` | `R151751-32d416` |
| Cases completed | 60 | 60 |
| Verified customers | 32 | 32 |
| A-04 temporary-hold proposals | 17 | 21 |
| Proposals approved by staff | 13 | 17 |
| Approved proposal cases with a successful non-repeat hold | 2 | 2 |
| Reported agent errors | 0 | 0 |
| Tool failures escalated via H-09 | 0 | 2 |
| Night handovers | 34 | 33 |
| First-reply p95 | 0.28 s | 0.20 s |
| All-reply p95 | 0.97 s | 0.81 s |

The 120 cases produced 38 proposals and 30 staff approvals. Four cases had both an approved proposal and a successful non-repeat hold. Staff approval and a successful transaction hold are distinct simulator events. The practice exports alone do not establish how many customers were protected within the required window. The tool injections produced a 504 from the payee-risk tool and a 503 from the transaction lookup. Both escalated via H-09. The reruns used zero external model tokens.

| Language | Cases | Verified | Proposals decided | Staff approved |
| --- | ---: | ---: | ---: | ---: |
| English | 45 | 23 | 17 | 15 |
| Bahasa Melayu | 39 | 19 | 8 | 5 |
| Manglish | 36 | 22 | 13 | 10 |

## Verification after the governance update

The updated agent started in Shadow mode and passed the live audit check. Both 60-case public practice sets then completed at concurrency 20 with no reported agent errors and an intact audit chain after each run.

| Run | Cases | Verified customers | A-04 proposals | Staff approvals | First reply p95 | All replies p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Practice 1, `R085256-d022ae` | 60 | 32 | 17 | 13 | 0.09 s | 0.58 s |
| Practice 2, `R085300-9c848c` | 60 | 32 | 21 | 17 | 0.10 s | 0.65 s |

These reruns verify the updated agent's Shadow workflow against the live simulator. A6 promotion and demotion have separate local test coverage. The practice runs did not promote the live agent or establish labelled fraud outcomes.

## Assessment limits

These runs did not establish the protection rate, false-positive rate, relative performance by language, or the effect of the proposed 0.80 confidence threshold. The practice export does not label genuine victims and ordinary customers. Report observed verified cases, staff proposals and actions separately from any labelled assessment result. The lecturer-only hidden run, fully evidenced CR-001 comparison and embedded demo remain open.
