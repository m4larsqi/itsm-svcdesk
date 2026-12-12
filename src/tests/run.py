# ai-generated: 100% - Codex implemented the pytest runner and course summary line
import pytest


class Results:
    passed = 0
    failed = 0

    def pytest_runtest_logreport(self, report):
        if report.when == "call" and report.passed:
            self.passed += 1
        if report.failed:
            self.failed += 1


if __name__ == "__main__":
    results = Results()
    status = pytest.main(["-q", "test_api.py"], plugins=[results])
    print(f"ITSMLAB-TESTS: passed={results.passed} failed={results.failed}")
    raise SystemExit(status)
