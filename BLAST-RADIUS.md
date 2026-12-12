---
lab6_blast_radius:
  postmortem_action: {bug: ITSM-42, commit: b44df83b8cce96b932c1cfbe0f4df041fbb18cf7}
---
<!-- ai-generated: 100% - Codex documented the measured release, its SLO gate and the change decision. -->
# Blast radius

## Gate

The release uses the Lab 3 student SLO for searches over 30 days. The availability threshold is a burn rate of 10 against a 99% objective, or `10 × (1 − 0.99) = 10%` 5xx. The latency threshold is a burn rate of 8 against a 98% objective, or `8 × (1 − 0.98) = 16%` of completed searches taking longer than 110 ms. The two thresholds leave room for the dependency's background errors and latency below the minimum 30% hit rate of the seeded error and slow candidates. A fast error still counts against availability.

The gate compares counter snapshots at matching Prometheus evaluation times, starting each phase at a new baseline. It first mirrors the 40 searches per second without exposing candidate responses. Shadowing has to run for at least 15 seconds and count at least 150 complete searches. A hang can complete at most 120 and cannot clear this first gate. The weighted stages require 20 completions each. At 1% and 40 searches per second, that takes about 50 seconds despite the 20-second minimum dwell. At 25% the 25-second dwell should yield about 250 completions. A check every three seconds bounds how long a sustained breach can go unnoticed after the next scrape. Before the minimum sample the ratios are too sensitive to single requests. At 20 completions, three 5xx or four slow searches exceed the limits, so the first live stage still relies on the larger shadow sample for confidence. Missing or stale data cannot advance a stage. A flat count for 12 seconds or approaching the overall deadline rolls traffic back to stable.

The honest candidate's shadow window recorded 2 errors and no slow searches out of 514. The 1% step collected 20 completions in 53 seconds with no errors or slow searches. The 25% step collected 211 completions with one error and no slow searches. The observed proportions were well below their limits and the counts kept increasing, so promotion was supported by both performance and continued throughput.

Across 4,804 warm-up responses, the runner observed 0.25% bad availability and 0.04% bad latency from the stable build. Both background shares are well below half of their gate limits.

## Blast radius

The model `failures ≈ c + R × w × q × D` uses the offered rate `R = 40/s`, the fraction `w` of user traffic served by the candidate, release-induced transport failures `c`, and the fraction `q` of candidate requests newly affected by the defect. For every bad candidate, `w = 0` throughout its exposure because the proxy discarded the mirrored response. The durations below are the observed shadow windows, which bound the time a defect could have affected users if it had been exposed. The slow and errors fractions are signals at rollback, so the slow estimate can undercount responses still in flight.

| Run | Behaviour | Outcome | Measured | c | w | q | D (s) | Predicted |
|---|---|---|---:|---:|---|---:|---|---:|
| rc.1 | hang | rolled back | 0 | 0 | 0 | 1 after the stall | 15 | 0 |
| rc.2 | honest | promoted | 2 | about 1 | 0.01, 0.25, 1 | 0 excess | 53, 25, 15 | about 1 |
| rc.3 | slow | rolled back | 0 | 0 | 0 | 15/64 observed slow | 6 | 0 |
| rc.4 | errors | rolled back | 0 | 0 | 0 | 75/162 observed 5xx | 7 | 0 |

The honest run counted one headerless failure and three candidate 5xx against a stable-rate allowance of two, leaving two total. Three bad runs produced neither headerless failures nor 5xx from candidate responses. By comparison, a 25% exposure to a candidate failing 60% of requests would spend the entire 150-request ceiling in 25 seconds before adding any transport failures. Keeping initial measurement off the user path avoids that cost while still collecting enough searches to expose a hang.

## Change classification

The record declares a normal change with medium risk. This is a new image on a live dependency path, so the release owner should approve the candidate digest, exposure plan and maintenance window in advance. A routine, low-risk release profile could be made a standard change after repeated evidence against comparable traffic and standing authorisation for that profile. A serious incident could warrant an emergency change with a different approval path.

Reading the Compose plan and each Prometheus snapshot is read-only. Replacing the isolated canary, moving weights, promoting and rolling back are closed-loop actions because the script applies them directly according to the preconfigured policy. The script records no approval it cannot verify. In production I would require distinct approval for changes to the gate thresholds or the maximum first-stage weight. Restoring the stable route stays automatic because the stable container remains available throughout.

## Postmortem action

The Lab 4 checkpoint's ITSM-42 action asks for payment and shipping flags to begin at 1% after a simultaneous activation damaged checkout. The named release commit applies that first-exposure policy to the service-desk search release. It sends copies to the candidate first, then puts 1% of user searches on the candidate and waits for a decision from the 5xx, latency and throughput checks. A successful decision authorises the 25% stage under the same policy. The practice logs record each weight change and the metric samples that preceded promotion or rollback. The shop's own payment and shipping flag deployments are outside this stack.
