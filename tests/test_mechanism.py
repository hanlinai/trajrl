import copy

import pytest

from trajrl_validator.mechanism import (U16, StatementError, check_rails, derive,
                                        median_floor, strip, u16_weights)
from conftest import load_vectors

VECS = load_vectors()


@pytest.mark.parametrize("vec", VECS, ids=[v["name"] for v in VECS])
def test_vectors_rederive(vec):
    assert derive(vec["input"]) == vec["expected"]
    assert derive(strip(vec["expected"])) == vec["expected"]


@pytest.mark.parametrize("vec", VECS, ids=[v["name"] for v in VECS])
def test_vectors_pass_rails(vec):
    assert check_rails(vec["expected"]) == []


@pytest.mark.parametrize("vec", VECS, ids=[v["name"] for v in VECS])
def test_weights_sum(vec):
    assert sum(w[2] for w in vec["expected"]["weights"]) == U16


def _acct(res, ck):
    return next(a for a in res["accounts"] if a["coldkey"] == ck)


def test_carry_forward_doc_example():
    out = {v["name"]: v["expected"] for v in VECS}["carry_forward"]
    value = out["emission"]["value_uusd"]           # $5 pool, muh 17857 + 1000
    a = _acct(out, "5CK_A")
    assert a["gross_uusd"] == value * 17857 // 18857
    assert a["net_uusd"] == a["gross_uusd"] - 3_000_000   # the opening balance comes off the share
    assert a["closing_uusd"] == 0
    b = _acct(out, "5CK_B")                          # penalty larger than the share: the rest carries
    assert b["net_uusd"] == 0 and b["closing_uusd"] == 200_000_000 - b["gross_uusd"]


def test_unmappable_doc_example():
    out = {v["name"]: v["expected"] for v in VECS}["unmappable"]
    a = _acct(out, "5CK_A")
    dead, live = a["hotkeys"]
    assert dead["alloc_uusd"] == 0
    # the unmappable key's share is recycled, never moved to the live key
    assert live["alloc_uusd"] == a["net_uusd"] * live["gross_uusd"] // a["gross_uusd"]
    assert out["recycle"]["alloc_uusd"] >= dead["gross_uusd"]


def test_oversupply_never_exceeds_emission():
    out = {v["name"]: v["expected"] for v in VECS}["oversupply"]
    paid = sum(h["alloc_uusd"] for a in out["accounts"] for h in a["hotkeys"])
    # no cap, no concentration limit: the whole pool, less at most 1 uusd of dust per hotkey
    assert out["emission"]["value_uusd"] - len(out["accounts"]) <= paid <= out["emission"]["value_uusd"]


def test_median_floor():
    assert median_floor([3, 1, 2]) == 2
    assert median_floor([1, 2, 3, 6]) == 2
    with pytest.raises(StatementError):
        median_floor([])


def test_u16_tie_break_by_uid():
    w = u16_weights([("a", 5, 1), ("b", 2, 1), ("c", 9, 1)], 3)
    assert w == [["b", 2, 21845], ["a", 5, 21845], ["c", 9, 21845]]
    w = u16_weights([("a", 5, 1), ("b", 2, 1)], 2)
    assert w == [["b", 2, 32768], ["a", 5, 32767]]


def _basic():
    return copy.deepcopy({v["name"]: v["expected"] for v in VECS}["basic"])


def test_tampered_weight_fails_integrity():
    r = _basic()
    r["weights"][1][2] += 1
    r["weights"][0][2] -= 1
    assert "integrity:weights" in check_rails(r)


def test_inflated_supply_detected():
    r = _basic()
    r["accounts"][0]["hotkeys"][0]["alloc_uusd"] += 10
    assert any(f.startswith("integrity") for f in check_rails(r))


def test_planned_spec_not_payable():
    r = _basic()
    r["prices"][0]["status"] = "planned"
    assert "catalog:tdx.sbx-1" in check_rails(r)


def test_unknown_spec_fails_derive():
    r = _basic()
    r["accounts"][0]["hotkeys"][0]["supply"][0]["spec"] = "gpu.h100-niche"
    assert check_rails(r)[0].startswith("integrity:derive")


def test_constitution_pinned():
    r = _basic()
    r["rails"]["bonus_enabled"] = True
    from trajrl_validator.config import DEFAULT_RAILS
    assert "constitution:bonus_enabled" in check_rails(r, pinned_rails=DEFAULT_RAILS)
    assert check_rails(_basic(), pinned_rails=DEFAULT_RAILS) == []


def test_self_payment():
    r = _basic()
    assert "self_payment:5CK_B" in check_rails(r, team_keys={"5CK_B"})
    assert "self_payment:5HK_A1" in check_rails(r, team_keys={"5HK_A1"})


def test_continuity():
    r = _basic()
    assert check_rails(r, prev_closing={}) == []
    assert "continuity:5CK_C" in check_rails(r, prev_closing={"5CK_C": 5})
    assert "continuity:dropped:5CK_Z" in check_rails(r, prev_closing={"5CK_Z": 5})


def test_lowered_opening_balance_detected_by_continuity():
    r = _basic()
    acct = _acct(r, "5CK_C")
    acct["opening_uusd"] = 0
    r = derive(strip(r))
    assert check_rails(r, prev_closing={"5CK_C": 1_000_000})


def test_bonus_while_disabled_rejected():
    r = _basic()
    r["accounts"][0]["hotkeys"][0]["supply"][0]["eligible_muh"] = 10
    assert check_rails(r)[0].startswith("integrity:derive")


# ---- rule pool-v1: the miners' pool split evenly per verified unit-hour ----

def _vec(name):
    return copy.deepcopy({v["name"]: v for v in VECS}[name])


def test_pool_price_is_value_over_total_muh():
    out = derive(strip(_vec("two_miners")["expected"]))
    total_muh = sum(s["muh"] for a in out["accounts"] for h in a["hotkeys"] for s in h["supply"])
    price = out["emission"]["value_uusd"] * 1000 // total_muh
    assert {p["price_uusd"] for p in out["prices"]} == {price}


def test_solo_miner_takes_the_whole_pool():
    out = _vec("solo")["expected"]
    paid = sum(h["alloc_uusd"] for a in out["accounts"] for h in a["hotkeys"])
    assert out["recycle"]["alloc_uusd"] == out["emission"]["value_uusd"] - paid
    assert out["recycle"]["alloc_uusd"] <= 1


def test_dust_goes_to_recycle_and_weights_sum():
    out = _vec("dust")["expected"]
    assert out["recycle"]["alloc_uusd"] < 3
    assert sum(w[2] for w in out["weights"]) == U16


def test_no_supply_prices_zero_and_recycles_all():
    out = _vec("empty")["expected"]
    assert all(p["price_uusd"] == 0 for p in out["prices"])
    assert out["recycle"]["alloc_uusd"] == out["emission"]["value_uusd"]


def test_refuses_orders():
    inp = strip(_vec("two_miners")["expected"])
    inp["accounts"][0]["hotkeys"][0]["orders_uusd"] = 5
    with pytest.raises(StatementError, match="orders_uusd"):
        derive(inp)


def test_tampered_price_fails_integrity():
    out = _vec("two_miners")["expected"]
    out["prices"][0]["price_uusd"] += 1
    assert "integrity:prices" in check_rails(out)


def test_rejects_baseline_v1():
    out = _vec("two_miners")["expected"]
    out["rule_version"] = "baseline-v1"
    assert "rule_version:baseline-v1" in check_rails(out)
