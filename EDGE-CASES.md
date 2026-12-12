---
lab2_edge_cases:
  E1: {rule: R-08, count: 3}
  E2: {rule: R-06, count: 2}
  E3: {rule: R-09, count: 4}
  E4: {rule: R-10, count: 4}
  E5: {rule: R-12, count: 1}
  E6: {rule: R-13, count: 11}
---
<!-- ai-generated: 100% - Codex drafted the analysis from the practice log and the service responses -->

# Edge cases in the practice event log

## E1 - Clock skew produces a negative lead time

- What the log contains: Three commits appear later on the clock than the first successful production deployment that carried them.
- What a default definition would have done: Discarding these pairs would erase three observed deliveries from the sample. Keeping negative values would describe physically impossible elapsed times.
- Why the rule is defensible: Counting the pairs at zero preserves the sample size, and the anomaly count tells the dashboard reader how often measurement noise affected the result.

## E2 - A revert of a revert

- What the log contains: Two revert commits inherit the change identity through their reversion chain, including a revert of a revert.
- What a default definition would have done: Treating each SHA as separate work would make reversal and reapplication look like three distinct changes delivered.
- Why the rule is defensible: Transitive identity counts one unit of work. The original first commit remains visible in true lead time even when a later commit restores the change.

## E3 - A hotfix that never touched main

- What the log contains: Four distinct SHAs carried by qualifying production deployments came from branches other than main.
- What a default definition would have done: Filtering on main would remove deployed hotfixes from the dashboard and misstate what reached production.
- Why the rule is defensible: A production deployment is the evidence for delivery. Tallying off-main commits separately lets the reader see when the release path diverged from the normal branch.

## E4 - A deployment with zero linked commits

- What the log contains: Four production deployments inside the window have empty commit lists.
- What a default definition would have done: Filtering out empty lists would erase production operations, reducing the recorded frequency and changing both instability denominators.
- Why the rule is defensible: Each deployment still consumes operational effort and can affect production. Its empty list supplies zero lead-time pairs, which preserves the distinction between an operation and a code delivery.

## E5 - A deployment that failed and never recovered

- What the log contains: One failed production deployment has no recorded recovery under the covering-incident rule.
- What a default definition would have done: Substituting the end of the reporting window would invent a recovery. Dropping the failure everywhere would make reliability look better.
- Why the rule is defensible: The recovery median reflects observed recoveries, and the open-failure count and change fail rate keep unresolved failures visible to the reader.

## E6 - Overlapping incidents

- What the log contains: The incident intervals form eleven overlapping pairs under the half-open interval rule.
- What a default definition would have done: Merging incidents or adding overlapping durations would hide which failed deployments recovered together and distort the recovery median.
- Why the rule is defensible: Each failed deployment has one covering incident. This preserves the deployment as the unit of measurement, even when two deployments share a recovery instant.

## Gaming demonstration

R-11 counts every production deployment inside the window. I delayed two successful deployments carrying existing changes to the first instant outside the window. Then I added thirteen successful deployments carrying no commits. The service reported 2.523810 deployments per day, up from 2.000000, while the number of existing changes delivered fell from 65 to 57. Every original commit and incident remained in the log.

A target tied to deployment frequency alone would reward the release team for running extra production jobs while work that users are waiting for slips beyond the reporting period. The release manager could meet the activity target despite fewer changes reaching users. Reporting frequency alongside changes delivered makes that trade-off visible.
