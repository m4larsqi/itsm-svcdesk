<!-- ai-generated: 100% - Codex compared the receipted specification with the implementation and Tier A results -->

# Lab 1 specification and implementation comparison

| Requirements | Implementation | Evidence from the Lab 1 run |
|---|---|---|
| R-01, R-02, R-22, R-24 | Compose builds the API from the repository. The service listens on port 8080 and exposes a JSON health endpoint. | Tier A built the image, started Compose, and received HTTP 200 from the health endpoint. |
| R-04, R-05, R-06 | The API derives priority from the matrix and applies the P2 floor to VIP tickets. | The matrix checks passed. Check 2.46 observed `vip`, and the HTTP tests confirmed that a client-supplied priority is ignored. |
| R-07, R-09, R-10, R-11 | Transitions update timestamps in a SQLite transaction. Resolved tickets can reopen within seven days and retain their original deadlines. Closed tickets reject reopening. | Check 2.35 observed `immutable`. The test suite checked reopening at seven days, rejection one second later, and preservation of the deadline. |
| R-12, R-13, R-14, R-15, R-16 | P1 runs on elapsed time. P2–P4 consume Warsaw business hours, and an event breaches only after its due instant. | Check 2.41 observed `wallclock`. HTTP tests exercised a weekend, a deadline exactly at closing, the October time change, pause and breach boundaries. |
| R-20, R-21, R-25 | Creation validates the request fields. The enabled test clock accepts instants with offsets, and errors use a JSON envelope. | Tier A conformance passed. The test suite covered a missing ticket, invalid ticket data and a clock without a time-zone offset. |
| R-23 | Store tickets in SQLite on the `svcdesk-data` named volume so Compose can preserve the data across container restarts. | A separate Compose test created a ticket, restarted the service container, and retrieved the same ticket with every field unchanged. |

The observed `wallclock`, `immutable`, and `vip` values match the declarations in `DECISIONS.md` and the spec receipted in GitHub issue 520. The course grader checks publication order from that receipt.
