"""Доставка Notice, сезонная рассылка с журналом и напоминания «шины ждут»."""
from __future__ import annotations

import asyncio
import logging
from datetime import date

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from . import keyboards as kb
from . import ops, texts
from .config import Config
from .db import Repo

log = logging.getLogger(__name__)


async def safe_send(bot: Bot, chat_id: int, text: str, markup=None) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=markup)
        return True
    except TelegramAPIError as exc:  # заблокировал бота, удалил чат и т.п.
        log.warning("send to %s failed: %s", chat_id, exc)
        return False


async def deliver(bot: Bot | None, cfg: Config, notices: list[ops.Notice], skip: int | None = None) -> int:
    if bot is None:
        return 0
    sent = 0
    for n in notices:
        targets = list(cfg.admin_ids) if n.to == "admins" else [n.to]
        for chat in targets:
            if chat and chat != skip:
                sent += await safe_send(bot, chat, n.text, n.markup)
    return sent


async def run_broadcast(bot: Bot | None, repo: Repo, kind: str, pause: float = 0.05) -> tuple[int, int, int]:
    """«Старт сезона»: всем подписанным клиентам. Тестовые (демо) клиенты не получают сообщение, а попадают
    в журнал со статусом «демо». Возвращает (id рассылки, всего, доставлено)."""
    cfg = repo.cfg
    tests = {c["user_id"] for c in repo.clients() if c["is_test"]}
    results = []
    for uid, name, what, text in ops.broadcast_plan(repo, kind):
        if uid in tests:
            results.append((uid, name, what, "демо: в журнале"))
            continue
        ok = bot is not None and await safe_send(bot, uid, text, kb.book(cfg))
        results.append((uid, name, what, "доставлено" if ok else "ошибка"))
        await asyncio.sleep(pause)  # не упираемся в лимит Telegram (~30 сообщений/сек)
    if kind in cfg.raw["storage"]["reminders"]:
        tag = f"{cfg.now().year}-{kind}"
        stored = cfg.raw["storage"]["reminders"][kind]["stored"]
        for s in repo.storages():
            if s["season"] == stored:
                repo.mark_reminded(s["id"], tag)
    bid = repo.log_broadcast(kind, cfg.broadcasts[kind]["text"], results)
    return bid, len(results), sum(1 for r in results if r[3] != "ошибка")


async def storage_reminders(bot: Bot | None, repo: Repo, d: date, window: str | None = None) -> int:
    """«Ваши шины ждут» владельцам хранений. Без window - только в календарное окно из config.json."""
    cfg = repo.cfg
    window, items = ops.due_storage_reminders(repo, d, window)
    sent = 0
    for s in items:
        repo.mark_reminded(s["id"], f"{d.year}-{window}")  # сначала помечаем, чтобы не задублировать
        if s["user_id"] and s["user_id"] > 0 and bot is not None:
            sent += await safe_send(bot, s["user_id"], texts.tyres_wait(cfg, window, s["place"]), kb.book(cfg))
    return sent

