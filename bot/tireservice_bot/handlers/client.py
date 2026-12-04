"""Клиент: цена «от», онлайн-запись (кнопка на YClients), хранение шин с квитанцией, точки и загрузка."""
from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .. import keyboards as kb
from .. import ops, pricing, texts
from ..config import Config
from ..db import Repo
from ..notifier import deliver
from .common import edit_or_send

router = Router(name="client")


class Storage(StatesGroup):
    phone = State()


@router.message(CommandStart())
async def start(m: Message, cfg: Config, state: FSMContext):
    await state.clear()
    await m.answer(texts.welcome(cfg), reply_markup=kb.main_menu(cfg))


@router.callback_query(F.data == "menu")
async def menu(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await state.set_state(None)
    await edit_or_send(cb, texts.welcome(cfg), kb.main_menu(cfg))
    await cb.answer()


# --- цена ---
@router.callback_query(F.data == "price")
async def price(cb: CallbackQuery, cfg: Config):
    await edit_or_send(cb, "💰 Тип авто?", kb.vehicles(cfg))
    await cb.answer()


@router.callback_query(F.data.startswith("veh:"))
async def vehicle(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await state.update_data(vehicle=cb.data[4:])
    await edit_or_send(cb, "Радиус дисков?", kb.radii(cfg, "rad"))
    await cb.answer()


@router.callback_query(F.data.startswith("rad:"))
async def radius(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await state.update_data(radius=int(cb.data[4:]))
    await edit_or_send(cb, "Что делаем?", kb.jobs(cfg))
    await cb.answer()


@router.callback_query(F.data.startswith("job:"))
async def job(cb: CallbackQuery, cfg: Config, state: FSMContext):
    d = await state.get_data()
    if "vehicle" not in d or "radius" not in d:
        return await price(cb, cfg)
    q = pricing.tyre_quote(cfg, d["vehicle"], d["radius"], cb.data[4:])
    await edit_or_send(cb, texts.quote_card(q), kb.book(cfg))
    await cb.answer()


# --- контакты и загрузка ---
@router.callback_query(F.data == "phone")
async def phone_cb(cb: CallbackQuery, cfg: Config):
    await edit_or_send(cb, texts.phone(cfg), kb.main_menu(cfg))
    await cb.answer()


@router.callback_query(F.data == "pts")
async def points(cb: CallbackQuery, cfg: Config, repo: Repo):
    await edit_or_send(cb, texts.points(cfg, repo.load(), cfg.now().date()), kb.book(cfg))
    await cb.answer()


# --- хранение ---
@router.callback_query(F.data == "st")
async def storage(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await state.update_data(st={})
    await edit_or_send(cb, texts.ask_set(), kb.sets(cfg))
    await cb.answer()


async def _st(state: FSMContext, **kw) -> dict:
    d = (await state.get_data()).get("st", {})
    d.update(kw)
    await state.update_data(st=d)
    return d


@router.callback_query(F.data.startswith("sset:"))
async def st_set(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await _st(state, set=cb.data[5:])
    await edit_or_send(cb, texts.ask_radius(), kb.radii(cfg, "srad"))
    await cb.answer()


@router.callback_query(F.data.startswith("srad:"))
async def st_radius(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await _st(state, radius=int(cb.data[5:]))
    await edit_or_send(cb, texts.ask_season(), kb.seasons(cfg))
    await cb.answer()


@router.callback_query(F.data.startswith("sseason:"))
async def st_season(cb: CallbackQuery, cfg: Config, state: FSMContext):
    await _st(state, season=cb.data[8:])
    await edit_or_send(cb, texts.ask_point(cfg), kb.points(cfg, "spt"))
    await cb.answer()


@router.callback_query(F.data.startswith("spt:"))
async def st_point(cb: CallbackQuery, cfg: Config, state: FSMContext):
    d = await _st(state, point=cb.data[4:])
    if not {"set", "radius", "season", "point"} <= d.keys():
        return await storage(cb, cfg, state)
    tariff = pricing.storage_tariff(cfg, d["radius"], d["set"])
    await edit_or_send(cb, texts.storage_summary(cfg, d, tariff), kb.storage_confirm())
    await cb.answer()


@router.callback_query(F.data == "sok")
async def st_ok(cb: CallbackQuery, cfg: Config, state: FSMContext):
    d = (await state.get_data()).get("st", {})
    if not {"set", "radius", "season", "point"} <= d.keys():
        return await storage(cb, cfg, state)
    await state.set_state(Storage.phone)
    await cb.message.answer(texts.ask_phone(), reply_markup=kb.share_phone())
    await cb.answer()


@router.message(Storage.phone)
async def st_phone(m: Message, cfg: Config, repo: Repo, state: FSMContext, bot: Bot):
    num = m.contact.phone_number if m.contact else (m.text or "").strip()
    if sum(ch.isdigit() for ch in num) < 7:
        return await m.answer("Нужен номер телефона, например +375 29 123-45-67.", reply_markup=kb.share_phone())
    d = (await state.get_data()).get("st", {})
    await state.clear()
    s, notes = ops.create_storage(repo, user_id=m.from_user.id, name=m.from_user.full_name or "Клиент", phone=num,
                                  point=d["point"], set_kind=d["set"], radius=d["radius"], season=d["season"])
    await m.answer(texts.receipt(cfg, s), reply_markup=kb.REMOVE)
    await m.answer("Что дальше?", reply_markup=kb.main_menu(cfg))
    await deliver(bot, cfg, notes)


@router.callback_query(F.data == "my")
async def my(cb: CallbackQuery, cfg: Config, repo: Repo):
    await edit_or_send(cb, texts.my_storages(cfg, repo.storages(cb.from_user.id)), kb.main_menu(cfg))
    await cb.answer()


@router.message(Command("stop"))
async def stop(m: Message, repo: Repo):
    repo.set_subscribed(m.from_user.id, False)
    await m.answer("Сезонные напоминания выключены. Включить: /start")


@router.message(Command("phone"))
async def phone_cmd(m: Message, cfg: Config):
    await m.answer(texts.phone(cfg), reply_markup=kb.main_menu(cfg))
