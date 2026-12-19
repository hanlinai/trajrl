import threading
import time

from trajrl_validator.watchdog import Watchdog

REQUIRED = ("TRAJRL_WALLET", "TRAJRL_HOTKEY", "TRAJRL_MASTER_HOTKEY", "TRAJRL_OWNER_HOTKEY")


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_not_expired_while_disarmed_or_within_timeout():
    c = Clock()
    d = Watchdog(600, clock=c)
    c.t = 10_000
    assert d.expired() is None          # never armed
    d.arm()
    c.t += 600
    assert d.expired() is None          # exactly at the limit is fine
    d.disarm()
    c.t += 10_000
    assert d.expired() is None          # disarmed after the iteration


def test_expired_past_timeout():
    c = Clock()
    d = Watchdog(600, clock=c)
    d.arm()
    c.t += 601
    assert d.expired() == 601


def test_rearm_resets_the_clock():
    c = Clock()
    d = Watchdog(600, clock=c)
    d.arm()
    c.t += 500
    d.disarm()
    d.arm()
    c.t += 500
    assert d.expired() is None


def test_thread_fires_on_a_stuck_iteration():
    fired = threading.Event()
    seen = []
    d = Watchdog(0.05, check_s=0.01, on_expire=lambda ran: (seen.append(ran), fired.set()))
    d.start()
    d.arm()
    assert fired.wait(2), "watchdog did not fire"
    assert seen[0] > 0.05


def test_thread_quiet_when_iterations_finish():
    fired = threading.Event()
    d = Watchdog(0.2, check_s=0.01, on_expire=lambda ran: fired.set())
    d.start()
    for _ in range(10):
        d.arm()
        time.sleep(0.01)
        d.disarm()
    assert not fired.wait(0.3)


def test_zero_timeout_never_starts():
    d = Watchdog(0, on_expire=lambda ran: None)
    d.start()
    assert d._thread is None


def test_from_env_reads_tick_timeout():
    from trajrl_validator.config import from_env
    base = {k: "x" for k in REQUIRED}
    assert from_env(base).tick_timeout_s == 600
    assert from_env({**base, "TRAJRL_TICK_TIMEOUT_S": "120"}).tick_timeout_s == 120


def test_stuck_process_exits_with_code_70():
    import subprocess
    import sys
    code = ("import threading, time\n"
            "from trajrl_validator.watchdog import Watchdog\n"
            "d = Watchdog(0.2, check_s=0.05); d.start(); d.arm()\n"
            "threading.Event().wait()  # a call that never returns\n")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 70
    assert "[watchdog] loop iteration stuck" in r.stdout
