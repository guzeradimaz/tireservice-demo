from datetime import date

import pytest

from tireservice_bot import pricing


def test_tyre_quote_from(cfg):
    q = pricing.tyre_quote(cfg, "car", 17, "swap")
    assert q["total"] == 62 and q["from"] and pricing.price_label(q) == "от 62 BYN"
    assert pricing.tyre_quote(cfg, "crossover", 17, "swap")["total"] == 71  # 62 * 1.15 = 71.3
    with pytest.raises(ValueError):
        pricing.tyre_quote(cfg, "car", 23, "swap")


def test_storage_tariff(cfg):
    assert pricing.storage_tariff(cfg, 15, "tyres") == 60
    assert pricing.storage_tariff(cfg, 17, "wheels") == 80
    assert pricing.storage_tariff(cfg, 22, "tyres") == 95


def test_reminder_window(cfg):
    assert pricing.reminder_window(cfg, date(2027, 3, 25)) == "spring"
    assert pricing.reminder_window(cfg, date(2026, 10, 10)) == "autumn"
    assert pricing.reminder_window(cfg, date(2026, 12, 7)) is None


def test_placeholders_are_marked(raw):
    assert "ПРИМЕРНЫЕ" in raw["_note"] and "демо" in raw["price_note"] and "демо" in raw["hours_note"]
    assert raw["business"]["yclients_placeholder"] and "TODO" in raw["business"]["_yclients_todo"]
    assert "уточнить" in raw["business"]["network_note"]
    assert not next(p for p in raw["points"] if p["id"] == "chkalova")["verified"]
