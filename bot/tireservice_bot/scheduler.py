"""Раз в час: если идёт окно «весна»/«осень» из config.json - напоминаем «Ваши шины ждут» (один раз за сезон)."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot

from .config import Config
from .db import Repo
from .notifier import storage_reminders

log = logging.getLogger(__name__)


async def tick(bot: Bot, cfg: Config, repo: Repo) -> int:
    now = cfg.now()
    if not 10 <= now.hour < 20:  # не пишем клиентам ночью
        return 0
    return await storage_reminders(bot, repo, now.date())


async def reminders_loop(bot: Bot, cfg: Config, repo: Repo, every: int = 3600) -> None:
    while True:
        try:
            await tick(bot, cfg, repo)
        except Exception:  # noqa: BLE001 - цикл не должен умирать
            log.exception("reminder tick failed")
        await asyncio.sleep(every)
