"""Владелец (ADMIN_IDS или /demo_admin): хранение, клиенты по сезонам, «Старт сезона», журнал, загрузка точек."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import keyboards as kb
from .. import ops, texts
from ..config import Config
from ..db import Repo
from ..notifier import run_broadcast
from .common import IsAdmin, edit_or_send

router = Router(name="admin")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


def _hello(cfg: Config, repo: Repo) -> str:
    return texts.admin_hello(cfg, len(repo.storages()), len(repo.clients()))


@router.message(Command("admin"))
async def admin(m: Message, cfg: Config, repo: Repo):
    await m.answer(_hello(cfg, repo), reply_markup=kb.admin_menu())


@router.callback_query(F.data == "adm:menu")
async def admin_cb(cb: CallbackQuery, cfg: Config, repo: Repo):
    await edit_or_send(cb, _hello(cfg, repo), kb.admin_menu())
    await cb.answer()


@router.callback_query(F.data == "adm:st")
async def storages(cb: CallbackQuery, cfg: Config, repo: Repo):
    await edit_or_send(cb, texts.storage_list(cfg, repo.storages()), kb.admin_menu())
    await cb.answer()


@router.callback_query(F.data == "adm:cl")
async def clients(cb: CallbackQuery, repo: Repo):
    await edit_or_send(cb, texts.clients_by_season(ops.clients_by_season(repo)), kb.admin_menu())
    await cb.answer()


# --- «Старт сезона» ---
@router.message(Command("season"))
async def season(m: Message, cfg: Config):
    await m.answer(texts.season_menu(), reply_markup=kb.season(cfg))


@router.callback_query(F.data == "adm:season")
async def season_cb(cb: CallbackQuery, cfg: Config):
    await edit_or_send(cb, texts.season_menu(), kb.season(cfg))
    await cb.answer()


@router.callback_query(F.data.startswith("bc:"))
async def season_preview(cb: CallbackQuery, cfg: Config, repo: Repo):
    kind = cb.data[3:]
    plan = ops.broadcast_plan(repo, kind)
    n_st = sum(1 for p in plan if p[2] == "storage")
    await edit_or_send(cb, texts.season_preview(cfg, kind, len(plan), n_st), kb.season_confirm(kind, len(plan)))
    await cb.answer()


@router.callback_query(F.data.startswith("bcgo:"))
async def season_send(cb: CallbackQuery, repo: Repo, bot: Bot):
    await cb.answer("Отправляю…")
    bid, total, ok = await run_broadcast(bot, repo, cb.data[5:])
    await edit_or_send(cb, texts.season_done(total, ok, bid), kb.admin_menu())


async def _log(repo: Repo) -> str:
    heads = repo.last_broadcasts(3)
    return texts.broadcast_stats(heads, repo.broadcast_log(heads[0]["id"]) if heads else [])


@router.callback_query(F.data == "adm:log")
async def log_cb(cb: CallbackQuery, repo: Repo):
    await edit_or_send(cb, await _log(repo), kb.admin_menu())
    await cb.answer()


@router.message(Command("stats"))
async def stats(m: Message, repo: Repo):
    await m.answer(await _log(repo), reply_markup=kb.admin_menu())


# --- загрузка точек (видна на сайте через /api/load) ---
@router.callback_query(F.data == "adm:load")
async def load(cb: CallbackQuery, cfg: Config, repo: Repo):
    await edit_or_send(cb, texts.load_menu(cfg, repo.load()), kb.load_points(cfg))
    await cb.answer()


@router.callback_query(F.data.startswith("ldp:"))
async def load_point(cb: CallbackQuery, cfg: Config):
    point = cb.data[4:]
    await edit_or_send(cb, f"🚦 {cfg.points[point]['name']}: какая загрузка?", kb.load_levels(cfg, point))
    await cb.answer()


@router.callback_query(F.data.startswith("ld:"))
async def load_set(cb: CallbackQuery, cfg: Config, repo: Repo):
    _, point, level = cb.data.split(":")
    repo.set_load(point, level)
    await edit_or_send(cb, texts.load_menu(cfg, repo.load()) + "\n\nНа сайте уже обновилось.", kb.load_points(cfg))
    await cb.answer("Готово")
