# ai-generated: 100% - Codex wrote positive and negative Semgrep fixtures.
import os

import httpx


# ruleid: svcdesk-test-clock-config
test_clock = os.environ.get("SVCDESK_TEST_CLOCK", "")
# ok: svcdesk-test-clock-config
database_path = os.environ.get("SVCDESK_DB", "svcdesk.db")

# ruleid: svcdesk-upstream-client-config
internal_client = httpx.AsyncClient(timeout=3.0, trust_env=False)
# ok: svcdesk-upstream-client-config
other_client = httpx.AsyncClient(timeout=3.0, trust_env=True)
