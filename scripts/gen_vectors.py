"""Regenerate spec/vectors/*.json from the Python reference derivation.

    python scripts/gen_vectors.py

The provider's TypeScript implementation is tested against these files.
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from trajrl_validator.mechanism import derive  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent.parent / "spec" / "vectors"
RAILS = {"version": 2, "bonus_enabled": False, "bonus_budget_ppm": 100000, "bonus_cap_ppm": 200000}


def price(spec, status="live", cls="sandbox"):
    # pool-v1: price_uusd is derived (the pool per reference-unit-hour), not an input.
    return {"class": cls, "spec": spec, "status": status}


def hk(hotkey, uid, supply=(), orders=0):
    return {"hotkey": hotkey, "uid": uid,
            "supply": [{"spec": s, "muh": m, "eligible_muh": e} for s, m, e in supply],
            "orders_uusd": orders}


def acct(ck, hotkeys, pen=0, opening=0):
    return {"coldkey": ck, "opening_uusd": opening, "penalties_uusd": pen, "hotkeys": hotkeys}


def base(tempo, accounts, *, alpha=147_600_000_000, alpha_usd=1_490_000, rails=None, prices=None):
    return {
        "v": 1, "netuid": 11, "tempo": tempo,
        "window": {"start_block": tempo * 361, "end_block": (tempo + 1) * 361,
                   "start_ts": 1_763_000_000 + tempo * 4332, "end_ts": 1_763_000_000 + (tempo + 1) * 4332},
        "rule_version": "pool-v1", "catalog_version": 1,
        "rails": dict(rails or RAILS),
        "inputs_digest": "0" * 64,
        "prices": prices or [price("tdx.sbx-1"), price("tdx.sbx-4")],
        "emission": {"alpha_budget_rao": alpha, "alpha_price_uusd": alpha_usd},
        "accounts": accounts,
        "recycle": {"hotkey": "5OWNER", "uid": 0},
        "allocation": None,
        "exceptions": [],
    }


H = 1000  # one reference-unit-hour in muh (coefficient applied: an sbx-4 hour is 4 * H)
CASES = {
    # 3 providers: the pool is split by muh, penalties burned.
    "basic": base(100, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 3 * 1200, 0)]), hk("5HK_A2", 7, [("tdx.sbx-4", 4 * 2 * 1200, 0)])]),
        acct("5CK_B", [hk("5HK_B1", 5, [("tdx.sbx-1", 10 * 1200, 0)])]),
        acct("5CK_C", [hk("5HK_C1", 9, [("tdx.sbx-1", 1200, 0)])], pen=100_000),
    ]),
    # Many providers with a lot of supply: still exactly the pool, no cap on the big ones.
    "oversupply": base(101, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 400 * H, 0)])]),
        acct("5CK_B", [hk("5HK_B1", 5, [("tdx.sbx-1", 300 * H, 0)])]),
        acct("5CK_C", [hk("5HK_C1", 9, [("tdx.sbx-4", 4 * 150 * H, 0)])]),
        acct("5CK_D", [hk("5HK_D1", 11, [("tdx.sbx-1", 250 * H, 0)])]),
        acct("5CK_E", [hk("5HK_E1", 12, [("tdx.sbx-1", 260 * H, 0)])]),
        acct("5CK_F", [hk("5HK_F1", 13, [("tdx.sbx-1", 240 * H, 0)])]),
    ], alpha=147_600_000_000, alpha_usd=1_000_000),
    # A carried penalty balance: opening and new penalties come off the share; the rest carries.
    "carry_forward": base(102, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 17857, 0)])], opening=3_000_000),
        acct("5CK_B", [hk("5HK_B1", 5, [("tdx.sbx-1", 1000, 0)])], pen=200_000_000),
    ], alpha=1_000_000_000, alpha_usd=5_000_000),
    # A key off the metagraph: its share is not paid to the live key, it is recycled.
    "unmappable": base(103, [
        acct("5CK_A", [hk("5HK_DEAD", None, [("tdx.sbx-1", 357143, 0)]),
                       hk("5HK_LIVE", 4, [("tdx.sbx-1", 3571, 0)])]),
    ]),
    # No emission this tempo → 100% recycle, exception recorded.
    "zero_emission": base(107, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 5 * H, 0)])]),
    ], alpha=0),
    # No providers at all: price 0, everything recycled.
    "empty": base(108, []),
    # One miner alone takes the whole pool (no concentration cap).
    "solo": base(109, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 72 * H, 0)])]),
    ]),
    # Two miners 1:3, one with a penalty.
    "two_miners": base(110, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 30 * H, 0)])], pen=1000),
        acct("5CK_B", [hk("5HK_B1", 5, [("tdx.sbx-1", 90 * H, 0)])]),
    ]),
    # Very uneven muh: rounding dust is recycled and the weights still sum to 65535.
    "dust": base(111, [
        acct("5CK_A", [hk("5HK_A1", 3, [("tdx.sbx-1", 1, 0)])]),
        acct("5CK_B", [hk("5HK_B1", 5, [("tdx.sbx-1", 7, 0)])]),
        acct("5CK_C", [hk("5HK_C1", 9, [("tdx.sbx-1", 1_000_000_000, 0)])]),
    ]),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, inp in CASES.items():
        out = derive(inp)
        (OUT / f"{name}.json").write_text(json.dumps(
            {"name": name, "input": inp, "expected": out}, indent=1, sort_keys=True) + "\n")
        print(name, out["weights"], out["recycle"])


if __name__ == "__main__":
    main()
