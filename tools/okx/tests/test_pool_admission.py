"""Live admission is the candidate pool. No network and no live order."""

from __future__ import annotations

import pytest

from tools.okx.errors import LiveTradingDisabled
from tools.okx.guards import assert_live_place, assert_live_smoke_cancel, assert_live_trade_payload
from tools.okx.okx_config import load_pool

pytestmark = pytest.mark.usefixtures("clean_okx_env")


def test_pool_is_investable_and_has_official_contract_fields() -> None:
    pool = load_pool()
    assert len(pool.instruments) == 36
    assert all(row.status == "investable" for row in pool.instruments)
    sndk = pool.by_ticker["SNDK"]
    assert sndk.listing_state == "live"
    assert sndk.pending_contract_confirm is False
    assert sndk.min_sz == "0.001"
    assert sndk.lot_sz == "0.001"
    assert sndk.ct_val == "1"
    assert sndk.settle_ccy == "USDT"
    for row in pool.instruments:
        assert row.ticker
        assert row.name
        assert row.okx_inst_id.endswith("-USDT-SWAP")
        assert row.min_sz
        assert row.lot_sz
        assert row.tick_sz
        assert row.ct_val
        assert row.listing_state


def test_live_ioc_and_limit_are_admitted_for_a_pool_name() -> None:
    assert_live_place(
        inst_id="MU-USDT-SWAP",
        side="buy",
        sz="0.01",
        td_mode="isolated",
        ord_type="ioc",
        px="100",
    )
    assert_live_place(
        inst_id="QQQ-USDT-SWAP",
        side="buy",
        sz="0.02",
        td_mode="isolated",
        ord_type="limit",
        px="600",
        reduce_only=True,
        pos_side="short",
    )
    assert_live_smoke_cancel("COHR-USDT-SWAP")


def test_live_market_and_names_outside_the_pool_are_refused() -> None:
    with pytest.raises(LiveTradingDisabled, match="Market|candidate-pool|BTC-USDT"):
        assert_live_place(
            inst_id="MU-USDT-SWAP",
            side="buy",
            sz="0.01",
            td_mode="isolated",
            ord_type="market",
            px="100",
        )
    with pytest.raises(LiveTradingDisabled, match="BTC-USDT"):
        assert_live_place(
            inst_id="BTC-USDT-SWAP",
            side="buy",
            sz="0.01",
            td_mode="isolated",
            ord_type="limit",
            px="40000",
        )
    with pytest.raises(LiveTradingDisabled, match="candidate-pool|BTC"):
        assert_live_smoke_cancel("BTC-USDT")
    with pytest.raises(LiveTradingDisabled):
        assert_live_trade_payload(
            "POST",
            "/api/v5/trade/order",
            {
                "instId": "MU-USDT-SWAP",
                "tdMode": "isolated",
                "side": "buy",
                "ordType": "market",
                "sz": "0.01",
                "px": "1",
            },
        )


def test_live_size_must_match_the_official_lot() -> None:
    with pytest.raises(LiveTradingDisabled):
        assert_live_place(
            inst_id="INTC-USDT-SWAP",
            side="buy",
            sz="0.01",
            td_mode="isolated",
            ord_type="limit",
            px="20",
        )
    assert_live_place(
        inst_id="INTC-USDT-SWAP",
        side="buy",
        sz="0.1",
        td_mode="isolated",
        ord_type="ioc",
        px="20",
    )
