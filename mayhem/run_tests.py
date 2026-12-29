#!/usr/bin/python3
"""run_tests.py — run dockerfile-parse's own pytest suite and print a parseable summary line.

Invoked through the /mayhem/dockerfile-parse-tests ELF launcher (which puts /mayhem first on
PYTHONPATH), so the tests exercise the checked-out source. tests/test_parser.py asserts exact parsed
structures, labels, envs, args, parent images and rewritten content, so a no-op or
behavior-altering patch fails it.
"""
import os
import sys

import pytest

SRC = os.environ.get("SRC", "/mayhem")


class Counter:
    def __init__(self):
        self.passed = self.failed = self.skipped = 0

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            if report.passed:
                self.passed += 1
            elif report.failed:
                self.failed += 1
            elif report.skipped:
                self.skipped += 1
        elif report.failed:  # setup/teardown error
            self.failed += 1
        elif report.skipped:
            self.skipped += 1


def main():
    os.chdir(SRC)
    c = Counter()
    pytest.main(["-q", "-p", "no:cacheprovider", "tests"], plugins=[c])
    tests = c.passed + c.failed + c.skipped
    print(f"RUNTESTS tests={tests} passed={c.passed} failed={c.failed} skipped={c.skipped}")
    return 0 if c.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
