---
lab5_triage:
  image: ghcr.io/m4larsqi/itsm-svcdesk@sha256:e6d781883179bf57fcd078f8e2e452d7584325924187405481c32b39be910c3c
  sarif_receipt: 527
---
<!-- ai-generated: 100% - Codex documented the observed Trivy and Semgrep findings and compared the receipted scanner results. -->
# Triage

The image scan prompted dependency fixes before the successful run on `main`. The table also records the finding outside `lab5-canary/` in the five receipted SARIF reports.

| Tool | Rule | Decision | Reason |
|---|---|---|---|
| trivy | CVE-2025-62727 | fix | The production image contained Starlette 0.46.2. Updating FastAPI in requirements.txt let the image resolve Starlette 1.10.0, above the fixed version. |
| trivy | CVE-2026-48818 | fix | The FastAPI update replaced the affected Starlette with 1.10.0, above the fixed release. The image scan cleared this advisory. |
| trivy | CVE-2026-54283 | fix | The rebuilt image uses Starlette 1.10.0 with the form limit fix. The svcdesk test suite and the image gate both passed. |
| trivy | CVE-2025-47273 | fix | Trivy found setuptools 70.3.0 vendored by pip. The Dockerfile removes build-time pip after installing the application dependencies. |
| trivy | CVE-2026-97687 | fix | The flagged urllib3 copy came from the image's build-time pip. The service image no longer includes pip after installation. |
| trivy | CVE-2026-97689 | fix | Removing build-time pip also removed the affected vendored urllib3 copy from the service image. |
| trivy | CVE-2026-124709 | fix | The Dockerfile applies Debian security upgrades before packaging the service. In the verified image, libssl3t64 was updated to 3.5.10-1~deb13u1. |
| semgrep | dockerfile.security.missing-user.missing-user | accept | The rule reports both Dockerfile stages. The test image is confined to CI. The service stage still runs as root in its container, which preserves write access to existing SQLite volumes. Moving it to a dedicated UID needs an ownership migration and a restart test with an existing volume. |

## Bake-off

| Tool | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Gitleaks | 2 | 0 | 8 | 1.0000 | 0.2000 | 0.3333 |
| Grype | 2 | 0 | 8 | 1.0000 | 0.2000 | 0.3333 |
| OSV-Scanner | 2 | 0 | 8 | 1.0000 | 0.2000 | 0.3333 |
| Semgrep | 5 | 1 | 5 | 0.8333 | 0.5000 | 0.6250 |
| Trivy | 3 | 0 | 7 | 1.0000 | 0.3000 | 0.4615 |

I would keep Trivy as the dependency gate and Gitleaks as the secret gate. Trivy, Grype and OSV-Scanner all found the same two vulnerable dependencies, so making all three block builds would add no coverage in this run. Trivy's third match in the SARIF came from its secret scan. Gitleaks found two of the three planted secrets without any unmatched findings. Its 0.20 recall uses all ten defects as the denominator, including defects outside its scope.

Semgrep achieved the highest recall and found three source defects that the other tools missed. Its one unmatched finding among six counted results is enough to justify keeping the broad rules advisory for now. I would consider enforcing individual rules after measuring their precision on ordinary service changes. Across all five tools, three defects went undetected: one access-control defect, one SSRF defect and one hard-coded secret. Those misses call for review of application-specific trust boundaries and secret formats. The small set uses seeded examples and favours known patterns, so these recall figures are an optimistic estimate for everyday changes.
