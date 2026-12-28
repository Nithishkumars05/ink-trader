"""
Cross-platform, timeout-bounded human approval prompt.

INK Trader is a manual trading assistant (see app/execution/trade_queue.py
and application.py Phase 9): it never places an order without an
explicit human decision. This lives in a thread so it works the same
way on Windows and POSIX (unlike select() on stdin, which only works
on POSIX) -- the main loop still needs a hard timeout so an unattended
session doesn't hang forever waiting for a keypress.
"""

import sys
import threading


def request_approval(prompt, timeout_seconds):
    """
    Returns:
        True  - human typed y/yes
        False - human typed n/no (or anything else)
        None  - no interactive terminal attached, or no answer within
                the timeout. Callers must treat None as "do not
                execute", not as an implicit approval.
    """

    if not sys.stdin.isatty():
        return None

    result = {"value": None}

    def worker():
        try:
            result["value"] = input(prompt)
        except (EOFError, RuntimeError):
            result["value"] = None

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(timeout_seconds)

    if result["value"] is None:
        return None

    answer = result["value"].strip().lower()

    return answer in ("y", "yes")
