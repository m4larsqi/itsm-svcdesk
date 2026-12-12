---
lab4_comms:
  awareness: "2026-10-12T06:40:09Z"
  detection: "2026-10-12T06:39:19Z"
  classification: "2026-10-12T06:41:00Z"
  nis2:
    early_warning_due: "2026-10-13T06:40:09Z"
    notification_due: "2026-10-15T06:40:09Z"
    notification_sent: "2026-10-12T07:15:00Z"
    final_report_due: "2026-11-12T07:15:00Z"
  ksc:
    early_warning_due: "2026-10-13T06:39:19Z"
    notification_due: "2026-10-15T06:39:19Z"
    notification_sent: "2026-10-12T07:15:00Z"
    final_report_due: "2026-11-12T07:15:00Z"
  dora:
    initial_due: "2026-10-12T10:41:00Z"
    initial_sent: "2026-10-12T07:20:00Z"
    intermediate_due: "2026-10-15T07:20:00Z"
    intermediate_sent: "2026-10-12T12:00:00Z"
    final_due: "2026-11-12T12:00:00Z"
  log:
    - {at: "2026-10-12T06:50:00Z", to: "NIS2 competent CSIRT and KSC sectoral CSIRT", what: "Early warning with the observed disruption and service status"}
    - {at: "2026-10-12T07:15:00Z", to: "NIS2 competent CSIRT and KSC sectoral CSIRT", what: "Incident notification with order impact, observed recovery and evidence gaps"}
    - {at: "2026-10-12T07:20:00Z", to: "DORA competent financial authority", what: "Initial major incident notification and named contact"}
    - {at: "2026-10-12T12:00:00Z", to: "DORA competent financial authority", what: "Intermediate report with restoration status and provisional cause"}
    - {at: "2026-11-10T12:00:00Z", to: "Competent authorities for the three exercise tracks", what: "Separate final reports with validated findings and corrective actions"}
---
<!-- ai-generated: 100% - Codex calculated the exercise deadlines and drafted simulated communications -->

# Incident communications exercise

This is the hypothetical reporting log for the recorded incident. The exercise assumes that the entity and incident meet all three regimes' applicability and severity conditions. All times are in UTC and use the course's calendar arithmetic.

## The three instants

- **Detection (KSC).** 06:39:19 UTC is when ShopCheckoutErrors entered firing and the shop's monitoring identified abnormal checkout failures. The 24-hour and 72-hour clocks are anchored to that detection. [Polish amendment to the KSC Act, art. 11](https://eli.gov.pl/api/acts/DU/2026/252/text/T/D20260252L.pdf#page=19)
- **Awareness (NIS2).** 06:40:09 UTC is the recorded acknowledgement. In this simulation it marks the responder's confirmation of a significant incident after the P1 ticket was opened. The early warning and notification use elapsed hours from that time. The final-report clock starts at the simulated notification. [NIS2 Directive, art. 23](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=consolidation%3A2022L2555%2F20221227_0000040)
- **Classification (DORA).** 06:41:00 UTC is the simulated decision point after the checkout and payment indicators had corroborated the disruption. It falls within 24 hours of awareness, so classification plus four hours is the earlier deadline. The intermediate and final report clocks follow the simulated submissions. [Commission Delegated Regulation (EU) 2025/301, art. 5](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32025R0301)

## Communications

Send the early warning after the first recovery checks, followed by the NIS2 and KSC notifications with the observed failures and the limits of the impact count. For DORA, send the initial report to the competent financial authority with the classification and contact details, then update it with restoration status and the working diagnosis. Send each final report with the chronology, verified impact, cause assessment and corrective actions before its deadline.
