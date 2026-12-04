"""Демо-команды (только DEMO_MODE=1): режим владельца, сброс базы, «⏩ весна» - напоминание «шины ждут» сейчас."""
from __future__ import annotations

from aiogram import Bot, Router
from aiogram.filters import Command, Filter
from aiogram.types import Message

from .. import keyboards as kb
from ..config import Config
from ..db import Repo
from ..notifier import storage_reminders
from ..seed import seed

router = Router(name="demo")


class DemoOn(Filter):
    async def __call__(self, m: Message, cfg: Config) -> bool:
        return cfg.demo_mode


router.message.filter(DemoOn())

HELP = ("<b>Демо-команды</b>\n"
        "/demo_admin - режим владельца вкл/выкл\n"
        "/demo_spring - «⏩ весна»: напоминание «шины ждут» сейчас\n"
        "/demo_reset - сбросить базу (5 тестовых клиентов, 3 хранения)\n"
        "/admin, /season, /stats - панель владельца")


@router.message(Command("demo"))
async def demo_help(m: Message):
    await m.answer(HELP)


@router.message(Command("demo_admin"))
async def demo_admin(m: Message, cfg: Config, repo: Repo):
    uid = m.from_user.id
    if uid in cfg.admin_ids:
        cfg.admin_ids.discard(uid)
        await m.answer("Режим владельца выключен.", reply_markup=kb.main_menu(cfg))
    else:
        cfg.admin_ids.add(uid)
        await m.answer("🛠 Вы владелец (демо). Сюда придут новые хранения.", reply_markup=kb.admin_menu())


@router.message(Command("demo_reset"))
async def demo_reset(m: Message, repo: Repo):
    repo.clear()
    n = seed(repo)
    await m.answer(f"Сбросил. Тестовых клиентов: {n}, на хранении: {len(repo.storages())}.")


@router.message(Command("demo_spring"))
async def demo_spring(m: Message, cfg: Config, repo: Repo, bot: Bot):
    sent = await storage_reminders(bot, repo, cfg.now().date(), window="spring")
    await m.answer(f"⏩ Весна: «шины ждут» отправлено {sent} (тестовые клиенты - только в журнал).")
