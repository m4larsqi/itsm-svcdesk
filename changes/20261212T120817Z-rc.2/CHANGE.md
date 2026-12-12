---
lab6_change:
  id: CHG-20261212T120817Z
  candidate: "itsmlab.local/lab6-candidate:a88f88ce1793"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: normal
  risk: medium
  rollback_plan: "Restore Caddy weights to stable 100, canary 0, shadow 0. Keep the stable container running and verify the active weights before reporting rollback."
  started: 2026-12-12T12:08:17Z
  finished: 2026-12-12T12:10:08Z
  outcome: promoted
  reason: "shadow and all weighted stages met their sample, availability and latency thresholds"
  actions:
    - {at: 2026-12-12T12:08:18Z, action: "read Compose and the configured SLO, burn rates and release steps", autonomy: read-only}
    - {at: 2026-12-12T12:08:18Z, action: "isolate the candidate before replacing its container", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:18Z, action: "start the candidate container at zero user weight and check health", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:19Z, action: "isolate the candidate to close the previous measurement window before shadow", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:24Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077303", autonomy: read-only}
    - {at: 2026-12-12T12:08:24Z, action: "start shadow at weights 0/0/100", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:27Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077306", autonomy: read-only}
    - {at: 2026-12-12T12:08:30Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077309", autonomy: read-only}
    - {at: 2026-12-12T12:08:33Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077312", autonomy: read-only}
    - {at: 2026-12-12T12:08:37Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077316", autonomy: read-only}
    - {at: 2026-12-12T12:08:40Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077319", autonomy: read-only}
    - {at: 2026-12-12T12:08:40Z, action: "isolate the candidate to close the previous measurement window before weighted 1%", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:45Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077324", autonomy: read-only}
    - {at: 2026-12-12T12:08:45Z, action: "start weighted 1% at weights 99/1/0", autonomy: closed-loop}
    - {at: 2026-12-12T12:08:48Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077327", autonomy: read-only}
    - {at: 2026-12-12T12:08:51Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077330", autonomy: read-only}
    - {at: 2026-12-12T12:08:54Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077333", autonomy: read-only}
    - {at: 2026-12-12T12:08:57Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077336", autonomy: read-only}
    - {at: 2026-12-12T12:09:00Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077339", autonomy: read-only}
    - {at: 2026-12-12T12:09:04Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077343", autonomy: read-only}
    - {at: 2026-12-12T12:09:07Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077346", autonomy: read-only}
    - {at: 2026-12-12T12:09:10Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077349", autonomy: read-only}
    - {at: 2026-12-12T12:09:13Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077352", autonomy: read-only}
    - {at: 2026-12-12T12:09:16Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077355", autonomy: read-only}
    - {at: 2026-12-12T12:09:19Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077358", autonomy: read-only}
    - {at: 2026-12-12T12:09:22Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077361", autonomy: read-only}
    - {at: 2026-12-12T12:09:25Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077364", autonomy: read-only}
    - {at: 2026-12-12T12:09:28Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077367", autonomy: read-only}
    - {at: 2026-12-12T12:09:31Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077370", autonomy: read-only}
    - {at: 2026-12-12T12:09:35Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077374", autonomy: read-only}
    - {at: 2026-12-12T12:09:38Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077377", autonomy: read-only}
    - {at: 2026-12-12T12:09:38Z, action: "isolate the candidate to close the previous measurement window before weighted 25%", autonomy: closed-loop}
    - {at: 2026-12-12T12:09:43Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077382", autonomy: read-only}
    - {at: 2026-12-12T12:09:43Z, action: "start weighted 25% at weights 75/25/0", autonomy: closed-loop}
    - {at: 2026-12-12T12:09:46Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077385", autonomy: read-only}
    - {at: 2026-12-12T12:09:49Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077388", autonomy: read-only}
    - {at: 2026-12-12T12:09:52Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077391", autonomy: read-only}
    - {at: 2026-12-12T12:09:55Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077394", autonomy: read-only}
    - {at: 2026-12-12T12:09:58Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077397", autonomy: read-only}
    - {at: 2026-12-12T12:10:01Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077400", autonomy: read-only}
    - {at: 2026-12-12T12:10:05Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077404", autonomy: read-only}
    - {at: 2026-12-12T12:10:08Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077407", autonomy: read-only}
    - {at: 2026-12-12T12:10:08Z, action: "promote the candidate to all traffic after all gates passed", autonomy: closed-loop}
---
# Change record

## Why this change type

This candidate replaces code on a user-facing path. The institution running a production release should approve
the image, window and exposure plan before the run. The gate can carry out that plan, but it does not supply the
approval. A standard change would also need a standing authorisation backed by a history of routine deployments.

## Risk and what bounds it

During shadowing the stable build provides all user responses. User exposure starts at 1 percent and increases to
25 percent only after a healthy shadow and first step. Failed search responses, slow responses and stalled search
counters can each cause rollback. The stable process is left in place and the proxy's weights can be returned
to stable-only routing while the candidate remains isolated.
