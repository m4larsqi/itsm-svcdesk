---
svcdesk_decisions:
  C1: wallclock
  C2: immutable
  C3: vip
---
<!-- ai-generated: 100% - Codex drafted the decision analysis from the receipted specification -->

# Decisions

## C1 - SLA clock for P1

**Decision:** Apply R-14 to both P1 deadlines. Keep the R-13 business-hours calendar for P2 through P4.

**Rejected alternative:** Pause P1 deadlines outside business hours. An outage reported on Friday evening would then have its first due time on Monday.

**Reason:** The P1 matrix cell represents organisation-wide work stoppage. Counting elapsed time makes the SLA reflect the disruption whenever it starts, including when a business window closes during a P1 ticket.

**Service owner:** The incident management owner signs off because the P1 targets create after-hours staffing and escalation obligations.

**Customer outcome:** Staff can see an overnight acknowledgement or resolution breach as it happens. Meeting the target depends on after-hours coverage.

## C2 - Closed tickets and reopening

**Decision:** Apply R-09 to all closed tickets. Keep the R-10 seven-day reopen window for resolved tickets and preserve original deadlines.

**Rejected alternative:** Allow a closed ticket to reopen during the seven days following closure. That would clear its closure and resolution timestamps.

**Reason:** Closure records reporter acceptance and anchors the original incident's reporting. A related ticket presents a new occurrence with its own deadlines and preserves a reference for investigation.

**Service owner:** The service desk process owner owns the closure workflow and the integrity of historical reporting.

**Customer outcome:** Reporters can reopen a failed fix directly before closure. After closure they submit a related ticket, which adds a step and gives the next agent a link to the previous work.

## C3 - VIP reporters and the priority matrix

**Decision:** Apply R-06 after calculating R-04. Promote VIP P3 and P4 tickets to P2, keep P1 and P2, and preserve the R-05 rule against client-chosen priority.

**Rejected alternative:** Derive every ticket's final priority exclusively from impact and urgency. A low-impact VIP ticket would then keep its matrix value.

**Reason:** A P2 floor gives VIP cases visibility while reserving P1 for the organisation-wide stoppage cell. Low-impact VIP requests can compete with team-wide incidents for the same response target.

**Service owner:** The service desk product owner sets triage policy and is accountable for balancing VIP demand with ordinary queue capacity.

**Customer outcome:** VIP reporters get the P2 response target or better. Other reporters retain their matrix-based target while sharing the P2 queue with more requests.
