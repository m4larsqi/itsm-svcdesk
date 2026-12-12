---
lab6_change:
  id: CHG-20261212T121214Z
  candidate: "itsmlab.local/lab6-candidate:443c30b4337f"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: normal
  risk: medium
  rollback_plan: "Restore Caddy weights to stable 100, canary 0, shadow 0. Keep the stable container running and verify the active weights before reporting rollback."
  started: 2026-12-12T12:12:14Z
  finished: 2026-12-12T12:12:27Z
  outcome: rolled-back
  reason: "shadow failed availability: 75 of 162 searches returned 5xx (limit 0.1)"
  actions:
    - {at: 2026-12-12T12:12:14Z, action: "read Compose and the configured SLO, burn rates and release steps", autonomy: read-only}
    - {at: 2026-12-12T12:12:14Z, action: "isolate the candidate before replacing its container", autonomy: closed-loop}
    - {at: 2026-12-12T12:12:14Z, action: "start the candidate container at zero user weight and check health", autonomy: closed-loop}
    - {at: 2026-12-12T12:12:15Z, action: "isolate the candidate to close the previous measurement window before shadow", autonomy: closed-loop}
    - {at: 2026-12-12T12:12:20Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077539", autonomy: read-only}
    - {at: 2026-12-12T12:12:20Z, action: "start shadow at weights 0/0/100", autonomy: closed-loop}
    - {at: 2026-12-12T12:12:23Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077542", autonomy: read-only}
    - {at: 2026-12-12T12:12:26Z, action: "read canary scrape age, search count, 5xx count and latency bucket from Prometheus at 1797077545", autonomy: read-only}
    - {at: 2026-12-12T12:12:27Z, action: "restore stable-only weights 100/0/0", autonomy: closed-loop}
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
