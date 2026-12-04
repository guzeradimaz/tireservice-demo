"""Калькулятор «от» (тип авто × радиус × работа), тариф хранения, сезонные окна напоминаний.
Чистые функции; та же логика в public/data/engine.js (сверяется тестом test_js_engine.py)."""
from __future__ import annotations

import math
from datetime import date

from .config import Config


def _round(x: float) -> int:
    return int(math.floor(x + 0.5 + 1e-9))


def tyre_quote(cfg: Config, vehicle: str, radius: int, job: str) -> dict:
    veh = cfg.vehicles[vehicle]
    j = cfg.jobs[job]
    radius = int(radius)
    if radius not in cfg.radii:
        raise ValueError(f"radius {radius}")
    base = j["by_radius"][cfg.radii.index(radius)]
    return {
        "vehicle": vehicle, "radius": radius, "job": job,
        "title": f"{j['name']} · {veh['name']} · R{radius}",
        "hint": j["hint"],
        "total": _round(base * float(veh["k"])),
        "from": True,
        "note": cfg.raw["price_note"],
    }


def storage_tariff(cfg: Config, radius: int, set_id: str) -> int:
    extra = int(cfg.sets[set_id]["extra"])
    for t in cfg.raw["storage"]["tariffs"]:
        if int(radius) <= int(t["max_radius"]):
            return int(t["price"]) + extra
    raise ValueError(f"radius {radius}")


def _md(s: str) -> tuple[int, int]:
    m, d = s.split("-")
    return int(m), int(d)


def reminder_window(cfg: Config, d: date) -> str | None:
    """Какое окно напоминаний «шины ждут» активно в этот день: spring / autumn / None."""
    for key, w in cfg.raw["storage"]["reminders"].items():
        if _md(w["from"]) <= (d.month, d.day) <= _md(w["to"]):
            return key
    return None


def price_label(q: dict) -> str:
    return f"от {q['total']} BYN" if q.get("from") else f"{q['total']} BYN"
