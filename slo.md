---
lab3_slo:
  service: svcdesk
  route: /kb/search
  window: 30d
  slis:
    availability:
      objective: 0.99
      good: 'sum(rate(http_server_request_duration_seconds_count{job="svcdesk",http_request_method="GET",http_route="/kb/search",http_response_status_code!~"5.."}[5m]))'
      valid: 'sum(rate(http_server_request_duration_seconds_count{job="svcdesk",http_request_method="GET",http_route="/kb/search"}[5m]))'
      error_budget: {fraction: 0.01, minutes: 432}
    latency:
      objective: 0.98
      threshold_seconds: 0.11
      good: 'sum(rate(http_server_request_duration_seconds_bucket{job="svcdesk",http_request_method="GET",http_route="/kb/search",le="0.11"}[5m]))'
      valid: 'sum(rate(http_server_request_duration_seconds_count{job="svcdesk",http_request_method="GET",http_route="/kb/search"}[5m]))'
      error_budget: {fraction: 0.02, minutes: 864}
  alerts:
    - {alert: KbSearchErrorsBurnFast, sli: availability, burn_rate: 10, long_window: 30m, short_window: 5m}
    - {alert: KbSearchErrorsBurnSlow, sli: availability, burn_rate: 4, long_window: 1h, short_window: 10m}
---
<!-- ai-generated: 100% - Codex drafted the SLO from the local open-loop measurement -->

# SLO for knowledge-base search

## Availability

At least 99% of GET requests to the resolved search route should return a non-5xx response over 30 days. Invalid input is a valid observation and the resulting 4xx indicates that validation operated correctly. The budget permits 1% failed requests, equivalent to 432 minutes of constant traffic. The initial local run recorded three upstream failures across 2,400 responses. Upstream failures count because users lose search access regardless of which component returned the error. A one-minute calibration run gives a starting baseline for the objective.

## Latency

At least 98% of GET requests should finish within 110 ms. The 2% request budget corresponds to 864 minutes at constant traffic. The measured median was 16.8 ms and the p99 was 97.5 ms. The slow group appeared mainly from roughly 80 to 110 ms. The threshold covers most of that group and gives the objective room for variation between runs while retaining a meaningful bound on delays. The availability SLI independently counts failed requests, including quick failures.

## Alerts

| Alert | SLI | Burn rate | Long / short window | Budget spent over long window at threshold | Severity |
|---|---|---:|---|---:|---|
| KbSearchErrorsBurnFast | Availability | 10 | 30m / 5m | 0.69% | P1 page |
| KbSearchErrorsBurnSlow | Availability | 4 | 1h / 10m | 0.56% | P2 chat |

Both windows must exceed the threshold for five minutes. The fast rule pages when roughly one in ten searches is failing in both windows. The interruption is justified because incident triage depends on getting the knowledge-base results. The slower rule sends a chat notification for sustained failures above four percent. The desk can investigate the dependency and recent changes before repeated errors consume more of the budget.

## Buckets

The 30 boundaries in seconds are 0.005, 0.008, 0.012, 0.016, 0.02, 0.025, 0.03, 0.04, 0.05, 0.06, 0.065, 0.07, 0.075, 0.08, 0.085, 0.09, 0.095, 0.1, 0.105, 0.11, 0.115, 0.12, 0.125, 0.13, 0.14, 0.15, 0.2, 0.3, 1, and 3.

The measured 97.5 ms falls in (95, 100] ms, a 5 ms width or 5.1% of p99. Steps of 5 ms cover 60 to 130 ms for variation in the tail. Further boundaries extend the resolved band through 150 ms. The fast boundaries distinguish the median and most regular requests, and the wider upper buckets distinguish a severe slowdown from the slow mode.
