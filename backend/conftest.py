"""Cheap password hashing in tests, and a time limit for each test. The live app keeps
its strong settings.

bcrypt is slow on purpose, and the tests create many users, so they pay that cost
hundreds of times: a suite that takes a minute takes a few seconds with the cheapest
cost (4 rounds). The hashes are still real bcrypt hashes, so a test that checks for
one still passes. pytest loads this file before the tests import the app, and nothing
outside pytest loads it.

The time limit: a test whose body runs over TEST_TIME_LIMIT_SECONDS fails on its own, and
the rest of the suite still runs and writes its report. A stuck test (threads waiting on one
database connection, a loop no one stops) once held a whole run until it was killed, with
no results at all. The limit repeats every second, because a test stopped once can block
again while it waits for its own threads; and pytest exits when it is done, even if such
threads are still running.
"""

import os
import signal
import sys
import threading

import pytest

TEST_TIME_LIMIT_SECONDS = 300

try:
    import bcrypt
except ImportError:  # the app does not hash with bcrypt
    bcrypt = None

if bcrypt is not None:
    _gensalt = bcrypt.gensalt

    def _cheap_gensalt(rounds: int = 4, prefix: bytes = b"2b") -> bytes:
        return _gensalt(4, prefix)

    bcrypt.gensalt = _cheap_gensalt

try:
    from passlib.handlers.bcrypt import bcrypt as _passlib_bcrypt
except ImportError:  # the app does not hash with passlib
    _passlib_bcrypt = None

if _passlib_bcrypt is not None:
    _passlib_bcrypt.default_rounds = 4


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    """Fail a test whose body runs over the limit. Only the test body: fixtures and
    pytest's own work run without it. Only the main thread can use the alarm."""
    if not hasattr(signal, "SIGALRM") or threading.current_thread() is not threading.main_thread():
        yield
        return

    def over_time(signum, frame):
        pytest.fail(f"The test ran over {TEST_TIME_LIMIT_SECONDS} seconds.", pytrace=False)

    previous = signal.signal(signal.SIGALRM, over_time)
    signal.setitimer(signal.ITIMER_REAL, TEST_TIME_LIMIT_SECONDS, 1)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


_exit_status = 0


def pytest_sessionfinish(session, exitstatus):
    global _exit_status
    _exit_status = int(exitstatus)


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config):
    """The report is written by now. Threads a stopped test left running would keep
    Python from exiting, so exit without waiting for them."""
    main = threading.main_thread()
    if any(t is not main and not t.daemon for t in threading.enumerate()):
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(_exit_status)
