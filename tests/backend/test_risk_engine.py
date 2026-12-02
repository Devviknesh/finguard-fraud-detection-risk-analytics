from datetime import datetime, timedelta, timezone

from app.services.risk_engine import (
    DEFAULT_RULES_SEED,
    CandidateTxContext,
    HistoricalTxSnapshot,
    classify_risk_level,
    evaluate_transaction_rules,
)


def _default_rules_map():
    return {
        r["rule_code"]: {
            "weight": r["weight"],
            "is_enabled": True,
            "threshold_config": r["threshold_config"],
        }
        for r in DEFAULT_RULES_SEED
    }


def _baseline_history(base_time: datetime):
    daytime = base_time.replace(hour=10, minute=0, second=0, microsecond=0)
    return [
        HistoricalTxSnapshot(
            amount=2000.0,
            city="Mumbai",
            country="India",
            latitude=19.0760,
            longitude=72.8777,
            device_id="DEV-HOME-1",
            merchant_category="Retail & Groceries",
            status="SUCCESS",
            occurred_at=daytime - timedelta(days=5 - i),
        )
        for i in range(4)
    ]


def test_risk_level_boundaries():
    assert classify_risk_level(0)[0] == "LOW"
    assert classify_risk_level(29)[0] == "LOW"
    assert classify_risk_level(30)[0] == "MEDIUM"
    assert classify_risk_level(59)[0] == "MEDIUM"
    assert classify_risk_level(60)[0] == "HIGH"
    assert classify_risk_level(79)[0] == "HIGH"
    assert classify_risk_level(80)[0] == "CRITICAL"
    assert classify_risk_level(100)[0] == "CRITICAL"


def test_normal_transaction_scores_zero():
    now = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)  # 15:30 IST
    tx = CandidateTxContext(
        amount=2100.0,
        city="Mumbai",
        country="India",
        latitude=19.0760,
        longitude=72.8777,
        device_id="DEV-HOME-1",
        merchant_category="Retail & Groceries",
        status="SUCCESS",
        occurred_at=now,
        home_city="Mumbai",
        known_devices=["DEV-HOME-1"],
    )
    res = evaluate_transaction_rules(tx, _baseline_history(now), _default_rules_map())
    assert res.risk_score == 0
    assert res.risk_level == "LOW"
    assert res.is_flagged is False
    assert len(res.factors) == 0


def test_score_capped_at_100_when_all_rules_fire():
    now = datetime(2026, 12, 1, 20, 45, tzinfo=timezone.utc)  # 02:15 IST (late night)
    hist = _baseline_history(now)
    # Add rapid + failed + Mumbai recent tx 15 mins earlier to trigger velocity, failed, and implausible travel
    for m, st in [(40, "FAILED"), (30, "FAILED"), (15, "SUCCESS")]:
        hist.append(
            HistoricalTxSnapshot(
                amount=1500.0,
                city="Mumbai",
                country="India",
                latitude=19.0760,
                longitude=72.8777,
                device_id="DEV-HOME-1",
                merchant_category="Retail & Groceries",
                status=st,
                occurred_at=now - timedelta(minutes=m),
            )
        )

    tx = CandidateTxContext(
        amount=150000.0,
        city="London",
        country="UK",
        latitude=51.5072,
        longitude=-0.1276,
        device_id="DEV-ROGUE-999",
        merchant_category="Crypto & Digital Assets",
        status="SUCCESS",
        occurred_at=now,
        home_city="Mumbai",
        known_devices=["DEV-HOME-1"],
    )
    res = evaluate_transaction_rules(tx, hist, _default_rules_map())
    triggered_codes = {f.rule_code for f in res.factors}
    assert {
        "HIGH_AMOUNT_DEVIATION",
        "HIGH_FREQUENCY_VELOCITY",
        "UNFAMILIAR_LOCATION",
        "NEW_OR_UNFAMILIAR_DEVICE",
        "UNUSUAL_TIME",
        "REPEATED_FAILED_ATTEMPTS",
        "UNUSUAL_MERCHANT_CATEGORY",
        "IMPLAUSIBLE_TRAVEL",
    }.issubset(triggered_codes)
    assert res.risk_score == 100
    assert res.risk_level == "CRITICAL"
    assert res.is_flagged is True


def test_missing_history_new_customer_fallback():
    now = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    tx = CandidateTxContext(
        amount=60000.0,
        city="Delhi",
        country="India",
        latitude=28.7041,
        longitude=77.1025,
        device_id="DEV-NEW-1",
        merchant_category="Retail & Groceries",
        status="SUCCESS",
        occurred_at=now,
        home_city="Mumbai",
        known_devices=[],
    )
    res = evaluate_transaction_rules(tx, [], _default_rules_map())
    codes = {f.rule_code for f in res.factors}
    assert "HIGH_AMOUNT_DEVIATION" in codes
    assert "UNFAMILIAR_LOCATION" in codes
    assert res.risk_score == 40
    assert res.risk_level == "MEDIUM"


def test_future_transactions_are_excluded_no_leakage():
    now = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    future_tx = [
        HistoricalTxSnapshot(
            amount=500000.0,
            city="London",
            country="UK",
            latitude=51.5072,
            longitude=-0.1276,
            device_id="DEV-FUTURE-X",
            merchant_category="Luxury Jewellery",
            status="FAILED",
            occurred_at=now + timedelta(minutes=10),
        )
    ]
    tx = CandidateTxContext(
        amount=2500.0,
        city="Mumbai",
        country="India",
        latitude=19.0760,
        longitude=72.8777,
        device_id="DEV-HOME-1",
        merchant_category="Retail & Groceries",
        status="SUCCESS",
        occurred_at=now,
        home_city="Mumbai",
        known_devices=["DEV-HOME-1"],
    )
    res = evaluate_transaction_rules(tx, future_tx, _default_rules_map())
    assert res.risk_score == 0
    assert len(res.factors) == 0
