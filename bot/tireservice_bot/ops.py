"""Операции: хранение шин, напоминания «шины ждут», план сезонной рассылки, клиенты по сезонам."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from datetime import date

from . import pricing, texts
from .config import Config
from .db import Repo


@dataclass
class Notice:
    to: int | str  # user_id или "admins"
    text: str
    markup: object | None = None


def season_label(d: date) -> str:
    """Сезон визита для базы клиентов: «весна 2027», «осень 2026»."""
    if 2 <= d.month <= 7:
        return f"весна {d.year}"
    return f"осень {d.year if d.month >= 8 else d.year - 1}"


def create_storage(repo: Repo, *, user_id: int | None, name: str, phone: str, point: str, set_kind: str,
                   radius: int, season: str) -> tuple[object, list[Notice]]:
    cfg = repo.cfg
    tariff = pricing.storage_tariff(cfg, radius, set_kind)
    s = repo.add_storage(user_id=user_id, name=name, phone=phone, point=point, set_kind=set_kind, radius=radius,
                         season=season, tariff=tariff)
    if user_id:
        repo.upsert_client(user_id, name, phone, int(radius), season_label(cfg.now().date()),
                           f"хранение {s['place']}")
    return s, [Notice("admins", texts.owner_storage(cfg, s))]


def due_storage_reminders(repo: Repo, d: date, window: str | None = None) -> tuple[str | None, list]:
    """Хранения, которым пора написать «шины ждут». window=None - по календарю (config.storage.reminders)."""
    cfg = repo.cfg
    window = window or pricing.reminder_window(cfg, d)
    if not window:
        return None, []
    stored = cfg.raw["storage"]["reminders"][window]["stored"]
    tag = f"{d.year}-{window}"
    return window, [s for s in repo.storages() if s["season"] == stored and s["reminded_for"] != tag]


def broadcast_plan(repo: Repo, kind: str) -> list[tuple[int, str, str, str]]:
    """Кому что уйдёт при «Старт сезона»: (user_id, имя, 'storage'|'season', текст).
    У кого шины подходящего сезона на хранении - «Ваши шины ждут на месте ...», остальным - сезонный текст."""
    cfg = repo.cfg
    stored = cfg.raw["storage"]["reminders"][kind]["stored"]
    places: dict[int, str] = {}
    for s in repo.storages():
        if s["season"] == stored and s["user_id"] is not None:
            places.setdefault(s["user_id"], s["place"])
    out = []
    for c in repo.clients():
        uid = c["user_id"]
        if uid in places:
            out.append((uid, c["name"], "storage", texts.tyres_wait(cfg, kind, places[uid])))
        else:
            out.append((uid, c["name"], "season", texts.broadcast_text(cfg, kind)))
    return out


def clients_by_season(repo: Repo) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = OrderedDict()
    for c in sorted(repo.clients(), key=lambda r: r["season"] or "", reverse=True):
        groups.setdefault(c["season"] or "", []).append(c["name"])
    return groups
