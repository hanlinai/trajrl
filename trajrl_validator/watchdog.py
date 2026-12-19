"""Exit the process when one loop iteration runs too long.

bittensor's chain calls (metagraph, get_current_block, set_weights) have no timeout of their own: on 2026-12-11 a
validator's websocket to finney stopped answering mid-call and the loop sat there for 62 hours, setting no weights,
while the container's healthcheck failed 3,682 times. Docker does not restart an unhealthy container, so the watchdog
does the one thing that always works: it ends the process, and the container's restart policy starts a fresh one.
"""
from __future__ import annotations

import os
import threading
import time
from typing import Callable

EXIT_CODE = 70  # EX_SOFTWARE


class Watchdog:
    """`arm()` before an iteration, `disarm()` after it. If an armed iteration passes `timeout_s`, `on_expire` runs
    (by default: log and `os._exit`, which no stuck thread can block)."""

    def __init__(self, timeout_s: float, *, check_s: float = 5.0,
                 on_expire: Callable[[float], None] | None = None, clock: Callable[[], float] = time.monotonic):
        self.timeout_s, self.check_s, self._clock = timeout_s, check_s, clock
        self._on_expire = on_expire or _exit_process
        self._armed_at: float | None = None
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def arm(self) -> None:
        with self._lock:
            self._armed_at = self._clock()

    def disarm(self) -> None:
        with self._lock:
            self._armed_at = None

    def expired(self) -> float | None:
        """Seconds the armed iteration has run, when past the timeout; else None."""
        with self._lock:
            if self._armed_at is None:
                return None
            ran = self._clock() - self._armed_at
        return ran if ran > self.timeout_s else None

    def start(self) -> None:
        if self.timeout_s <= 0 or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="trajrl-watchdog", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while True:
            time.sleep(self.check_s)
            ran = self.expired()
            if ran is not None:
                self._on_expire(ran)
                return


def _exit_process(ran: float) -> None:
    print(f"[watchdog] loop iteration stuck for {ran:.0f}s; exiting so the container restarts", flush=True)
    os._exit(EXIT_CODE)
