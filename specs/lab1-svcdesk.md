<!-- ai-generated: 100% - Codex drafted this specification from the Lab 1 course package -->

# Lab 1 specification for svcdesk

The service gives desk agents a single HTTP interface for registering incidents, moving them through the desk workflow, and reporting SLA breaches. Monitoring uses the health endpoint. Tickets persist across container restarts so the desk can resume work and report against the same deadlines.

## Requirement decisions

| Decision | Required behaviour | Operational consequence |
|---|---|---|
| C1 `wallclock` (R-13 and R-14) | Both P1 deadlines run continuously. P2–P4 retain the business-hours clock. | An organisation-wide outage stays subject to its deadlines overnight and at weekends. The incident management owner must arrange after-hours coverage for that commitment. |
| C2 `immutable` (R-09 and R-10) | A resolved ticket may reopen within seven days. A closed ticket stays closed. Further work uses a new ticket with `related_to` pointing to the closed ticket. | Closure preserves the original response and resolution record. Reporters may need to file a new ticket if a fix fails after closure, and agents can follow the link to recover context. |
| C3 `vip` (R-05 and R-06) | Compute the matrix first. For VIP reporters, promote P3 and P4 to P2, leaving P1 and P2 as computed. Ignore client-supplied priority. | VIP tickets get the P2 response target or better. Low-impact VIP requests can compete with team-wide incidents for P2 capacity, which the service desk product owner must account for. |

## Tickets and HTTP interface (R-01–R-08, R-17–R-20, R-25)

Every response uses JSON. `GET /health` returns `200` with `{"status":"ok","service":"svcdesk"}`.

| Endpoint | Successful result |
|---|---|
| `POST /tickets` | `201` with the newly created ticket in state `new`. |
| `GET /tickets` | `200` with all matching tickets in an array. Optional exact-match `state` and `priority` filters apply together when both are supplied. |
| `GET /tickets/{id}` | `200` with the stored ticket. |
| `GET /tickets/{id}/sla` | `200` with the deadline and breach status defined below. |
| `POST /tickets/{id}/{action}` | `200` with the full updated ticket for a permitted action. |

Creation requires `title` (1–200 characters), `reporter.name` (1–100 characters), and integer `impact` and `urgency` (1–3). Optional fields are `description` (up to 4000 characters, default `""`), `reporter.email` (string or null, default null), `reporter.vip` (boolean, default false), and `related_to` (string or null, default null). Store `related_to` without looking up its target in Lab 1. Ignore unknown fields and client-supplied `id`, `state`, `priority`, event timestamps and `sla`.

The ticket returned by the service includes the stored input fields, a unique opaque `id`, the computed `priority`, its `state`, `created_at`, `acknowledged_at`, `resolved_at`, `closed_at`, and `sla` with `ack_due_at` and `resolve_due_at`. Use null for events that have yet to occur and UTC RFC 3339 with `Z` for all reported instants.

| Impact | Urgency 1 | Urgency 2 | Urgency 3 |
|---|---|---|---|
| 1 | P1 | P2 | P3 |
| 2 | P2 | P3 | P4 |
| 3 | P3 | P4 | P4 |

Apply the VIP rule after looking up this matrix. Invalid input returns `400` or `422` with a top-level `error` object. An unknown ticket returns `404` with an `error` object, including on an action or SLA request. Unknown paths return JSON `404`. A disallowed transition returns `409` with an `error` object and leaves the ticket intact.

## Ticket lifecycle (R-07–R-11)

| Action | Required state | Result | Timestamp effect |
|---|---|---|---|
| `ack` | `new` | `acknowledged` | Set `acknowledged_at` to request time. |
| `start` | `acknowledged` | `in_progress` | Preserve event timestamps. |
| `resolve` | `in_progress` | `resolved` | Set `resolved_at` to request time. |
| `close` | `resolved` | `closed` | Set `closed_at` to request time. |
| `reopen` | `resolved`, at most seven days after `resolved_at` | `in_progress` | Clear `resolved_at` and `closed_at`. Preserve acknowledgement and original deadlines. |

The reopen boundary includes the instant exactly seven days after resolution. Reopening from `closed` always returns `409`. No other transitions are allowed.

## SLA and request clock (R-12–R-17, R-21)

| Priority | Acknowledge within | Resolve within | Clock |
|---|---:|---:|---|
| P1 | 15 min | 4 h | Continuous |
| P2 | 1 h | 8 h | Business hours |
| P3 | 4 h | 24 h | Business hours |
| P4 | 8 h | 72 h | Business hours |

Compute both deadlines from creation and keep them fixed for the life of the ticket. Continuous targets add elapsed time directly. Business targets consume time in the local `Europe/Warsaw` window from 08:00 inclusive to 16:00 exclusive on Monday through Friday. Use the actual time zone offset for each business day and apply the same weekday rule to public holidays. When creation falls outside the window, count from the next opening. When a target is exhausted exactly at 16:00, use that closing instant as the deadline. The computed deadlines must match API.md vectors T1–T8 for the chosen clocks.

The SLA response contains `priority`, `ack_due_at`, `resolve_due_at`, `ack_breached`, `resolve_breached`, and `paused`. Compare each completed event with its original deadline. For a pending event compare the current request time with its deadline. A breach requires a strictly later instant. Reopening makes resolution pending again. Set `paused` only for business-clock tickets in `new`, `acknowledged`, or `in_progress` outside the business window.

With `SVCDESK_TEST_CLOCK` set to `1` or `true`, use a supplied `X-Test-Clock` RFC 3339 instant with an explicit offset for the current request. Reject a malformed enabled header with a JSON validation error. Otherwise use real UTC time. Requests may supply clock values earlier than previously stored event times and still follow the normal transition rules. Ticket lookup and listing return stored fields independently of the clock.

## Deployment and acceptance (R-22–R-24)

- The root Compose configuration builds `svcdesk` from the repository. The service listens on `0.0.0.0:8080` and sets `SVCDESK_TEST_CLOCK=1` in the course configuration.
- Install runtime dependencies at image build time. Starting and serving requests requires no outbound network access. The resolved Compose configuration uses no host-path bind mounts. Store tickets in a named volume so that container restarts preserve them.
- `docker compose up --wait svcdesk` and the health endpoint succeed within the same 120-second window. Verify Lab 1 against the published catalogue. In particular, check 2.41 reports the continuous P1 clock, 2.35 reports closed-ticket immutability, and 2.46 reports P2 for a VIP ticket with impact 3 and urgency 3.
