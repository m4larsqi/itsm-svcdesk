---
lab4_postmortem:
  ticket: "50ceffde-fa49-40b3-b4ca-957734d74bf7"
  detecting_alert: ShopCheckoutErrors
  onset: "2026-10-12T06:36:23Z"
  detection: "2026-10-12T06:39:19Z"
  acknowledgement: "2026-10-12T06:40:09Z"
  recovery: "2026-10-12T06:44:19Z"
  mttd_seconds: 176
  mtta_seconds: 50
  mttr_seconds: 476
  identified_flags: [paymentFailure, loadGeneratorFloodHomepage, recommendationCacheFailure]
---
<!-- ai-generated: 100% - Codex reconstructed the incident from the assigned recording and verified PromQL -->

# Postmortem for checkout orders failing during a traffic surge

## Date

The recorded incident occurred on 12 October 2026 in UTC. This postmortem was written on 12 December 2026 from the course recording.

## Authors

The Lab 4 incident analyst prepared this reconstruction from the captured metrics and ticket. The recorded on-call responder handled the page and recovery.

## Status

The detecting alert resolved in the recording. The analysis is complete and the action items are proposed for follow-up.

## Summary

Customers attempting checkout saw intermittent order failures during a surge in homepage traffic. The detecting alert resolved 7 minutes and 56 seconds after the recorded fault onset.

## Impact

The recorded checkout error counter reached eight failed PlaceOrder server spans, starting from zero when the error series first appeared. The five-minute failure ratio was about 23.6% at 06:40:30 UTC and 31.2% at 06:42:00 UTC. These are failed operation spans. A retry or repeated request can belong to the same customer.

```promql
sum(traces_span_metrics_calls_total{service_name="checkout",span_kind="SPAN_KIND_SERVER",span_name="oteldemo.CheckoutService/PlaceOrder",status_code="STATUS_CODE_ERROR"})
```

The ratio divides the rate of that error selector by the rate of the same span across all statuses. Frontend homepage traffic reached 64.29 spans per second in the three-minute window ending at 06:40:30 UTC. Recommendation server p99 was 48.24 ms at 06:43:30 UTC, against 5.94 ms on the pre-fault baseline. The order failure, homepage rate and recommendation observations can be reproduced with H4, J2 and J3 in the ledgers.

## Root Causes

`paymentFailure` explains the first checkout symptom. Payment's failing server Charge and internal charge operations coincide with checkout's failing client Charge and server PlaceOrder calls. That correlation and the disappearance of charge failures during recovery support an injected payment failure rather than a checkout-only fault.

`loadGeneratorFloodHomepage` explains the short-lived rise in frontend server traffic on GET /. Product-page requests stayed near their normal rate while the homepage alone peaked above 60 requests per second.

`recommendationCacheFailure` is the strongest resource explanation in the published pool. Recommendation process memory rose from 71,225,344 to 78,356,480 bytes alongside its slower tail. Email uptime increased continuously and its memory stayed near 58 MiB. The recommendation signal does not identify a cache implementation defect by itself. It is the differential evidence that favours the recommendation flag over the email memory-leak alternative.

## Trigger

The course injector began the fault at 06:36:23 UTC. The first identifiable customer-facing failure was on the payment path for checkout. The arrival of the injected fault and the impact on users are separate from the time at which the alert reached its firing state.

## Resolution

The recorded responder removed the fault conditions. The payment error rate stopped growing before the homepage's three-minute rate returned close to baseline. The injector's active gauge was zero by the 06:43:20 UTC sample. The detecting checkout alert ended at 06:44:19 UTC after the signal subsided. The snapshot establishes the order in which those effects were observed. It does not record individual toggle calls or establish their exact order. The recommendation histogram still included slower requests after the checkout alert cleared.

## Detection

`ShopCheckoutErrors` detected the rise in checkout errors at 06:39:19 UTC, 176 seconds after onset. The pager firing counter rose and the on-call created a P1 ticket, then acknowledged it 50 seconds after detection. Without the page, intermittent failures would first have been visible to shoppers or support through failed checkout attempts.

## Action Items

| Action Item | Type | Owner | Bug |
|---|---|---|---|
| Put checkout PlaceOrder errors and payment Charge errors on the same dashboard and link it from the P1 runbook. | mitigate | Checkout service owner | ITSM-401 |
| Put a separate per-route traffic guard on the synthetic homepage load and validate that the guard leaves ordinary routes unaffected. | prevent | Load generation owner | ITSM-402 |
| Add a recommendation cache stress test with process memory and p99 budgets, then exercise the safe disable procedure. | prevent | Recommendation service owner | ITSM-403 |

## Lessons Learned

The combined metrics made several concurrent symptoms distinguishable. Preserve route-level counters, dependency span labels and explicit query timestamps when responding to similar incidents.

### What went well

The checkout symptom paged reliably and the on-call recorded and acknowledged the P1 in svcdesk. Matching the client and server spans narrowed the dependency quickly.

### What went wrong

The recorded investigator switched to an incorrect date during its analysis. Empty responses at that date obscured what the earlier evidence had shown and the final answer missed two independent signals.

### Where we got lucky

Some payment and checkout calls still succeeded. The surviving traffic let responders distinguish intermittent payment errors from a complete checkout outage and measure the recovery independently of traffic stopping.

## Timeline

| UTC on 12 October 2026 | Evidence |
|---|---|
| 06:35:23 | Last quiet minute before onset. The recovered incident window and baseline came from the snapshot. |
| 06:36:23 | Fault onset recorded by the injector. |
| 06:39:19 | ShopCheckoutErrors entered firing. The pager subsequently recorded the firing notification. |
| 06:39:44 | P1 ticket created in svcdesk. |
| 06:40:09 | Recorded on-call acknowledged the ticket. |
| 06:40:30 | Retrospective H1, H3, J1 and J2 queries show correlated payment and checkout errors and a separate homepage traffic surge. |
| 06:43:30 | Retrospective J3 query shows the recommendation latency and memory signal. |
| 06:44:19 | Detecting alert resolved. |

## Supporting information

The [ticket](incident/ticket.json) and [snapshot](incident/tsdb-snapshot.tar.gz) are the original files from the assigned recording. The incident command recomputed the four instants from these files. The [first ledger](ai-rca-eval.json) and [second ledger](ai-rca-eval-2.json) record the exact PromQL and evaluation times. The course alert name in the recording is distinct from the example routing and symptom rules authored for this repository.

## Problem record

Incident record: 50ceffde-fa49-40b3-b4ca-957734d74bf7

Root cause: A payment failure injection interrupted order processing while homepage load and degraded recommendation-cache behaviour added separate symptoms.

Known error: Failing payment Charge calls propagate as failed checkout PlaceOrder calls. The homepage flood and recommendation degradation require route and resource measurements to distinguish them from that payment symptom.

Workaround: Disable the failing payment variant and verify checkout error recovery. Stop the synthetic homepage flood and disable the faulty recommendation variant, then check both affected signals separately.
