# Optional local classifier probe

The default practice configuration uses the offline rules classifier. An optional local model accepts only a list of recognised signal labels. It validates the returned case type and numerical confidence, counts returned tokens, and sends uncertain cases to staff. The model never receives customer chat text or selects an action.

I used the installed Ollama Qwen3.5 4B model through the local structured JSON endpoint on 12 December 2026. The isolated diagnostic allowed up to 50 seconds per request and one retry. The running agent retains a much shorter per-attempt timeout to protect response time.

| Input labels | Observed outcome | Elapsed | Reported input / output tokens |
| --- | --- | ---: | ---: |
| Scam, pending | Model unavailable after the retry window | 100.02 s | Unavailable |
| Takeover | Takeover, confidence 1.00 | 35.28 s | 86 / 22 |
| Merchant | Other, confidence 0.50 | 2.01 s | 85 / 21 |

The takeover classification exceeded the lecturer's 30-second investigation target. The merchant probe returned a disagreement and would route to staff under the application checks. Cold loading and queued inference can affect these three measurements. This is a diagnostic, and it cannot establish model accuracy or calibrate case confidence. No paid API was used. Keep the rules path for repeatable practice and configure an approved, measured model only after calibration.
