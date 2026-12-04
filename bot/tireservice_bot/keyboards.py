from __future__ import annotations

from aiogram.types import InlineKeyboardButton as B
from aiogram.types import InlineKeyboardMarkup as M
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from .config import Config


def _rows(btns: list[B], n: int) -> list[list[B]]:
    return [btns[i:i + n] for i in range(0, len(btns), n)]


def yclients(cfg: Config) -> B:
    return B(text="📅 Записаться онлайн", url=cfg.yclients)


def main_menu(cfg: Config) -> M:
    return M(inline_keyboard=[
        [B(text="💰 Цена", callback_data="price"), yclients(cfg)],
        [B(text="📦 Сдать шины на хранение", callback_data="st")],
        [B(text="🛞 Мои шины", callback_data="my"), B(text="📍 Точки и загрузка", callback_data="pts")],
        [B(text="📞 Телефон", callback_data="phone")],
    ])


def book(cfg: Config) -> M:
    return M(inline_keyboard=[[yclients(cfg)], [B(text="↩️ Меню", callback_data="menu")]])


def admin_menu() -> M:
    return M(inline_keyboard=[
        [B(text="📦 Хранение", callback_data="adm:st"), B(text="👥 Клиенты", callback_data="adm:cl")],
        [B(text="📣 Старт сезона", callback_data="adm:season")],
        [B(text="📊 Рассылки", callback_data="adm:log"), B(text="🚦 Загрузка", callback_data="adm:load")],
    ])


def vehicles(cfg: Config) -> M:
    return M(inline_keyboard=_rows([B(text=v["name"], callback_data=f"veh:{k}") for k, v in cfg.vehicles.items()], 2))


def radii(cfg: Config, prefix: str) -> M:
    return M(inline_keyboard=_rows([B(text=f"R{r}", callback_data=f"{prefix}:{r}") for r in cfg.radii], 5))


def jobs(cfg: Config) -> M:
    return M(inline_keyboard=[[B(text=j["name"], callback_data=f"job:{k}")] for k, j in cfg.jobs.items()])


def sets(cfg: Config) -> M:
    return M(inline_keyboard=[[B(text=s["name"], callback_data=f"sset:{k}")] for k, s in cfg.sets.items()])


def seasons(cfg: Config) -> M:
    return M(inline_keyboard=[[B(text=f"{s['emoji']} {s['name']}", callback_data=f"sseason:{k}")
                               for k, s in cfg.seasons.items()]])


def points(cfg: Config, prefix: str) -> M:
    return M(inline_keyboard=[[B(text=p["name"], callback_data=f"{prefix}:{k}")] for k, p in cfg.points.items()])


def storage_confirm() -> M:
    return M(inline_keyboard=[[B(text="✅ Оформить", callback_data="sok")], [B(text="↩️ Отмена", callback_data="menu")]])


def share_phone() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📱 Отправить номер", request_contact=True)]],
                               resize_keyboard=True, one_time_keyboard=True)


REMOVE = ReplyKeyboardRemove()


def season(cfg: Config) -> M:
    return M(inline_keyboard=[[B(text=b["button"], callback_data=f"bc:{k}")] for k, b in cfg.broadcasts.items()]
             + [[B(text="↩️ Назад", callback_data="adm:menu")]])


def season_confirm(kind: str, n: int) -> M:
    return M(inline_keyboard=[[B(text=f"📣 Отправить ({n})", callback_data=f"bcgo:{kind}")],
                              [B(text="↩️ Отмена", callback_data="adm:season")]])


def load_points(cfg: Config) -> M:
    return M(inline_keyboard=[[B(text=f"🚦 {p['short']}", callback_data=f"ldp:{k}") for k, p in cfg.points.items()],
                              [B(text="↩️ Назад", callback_data="adm:menu")]])


def load_levels(cfg: Config, point: str) -> M:
    return M(inline_keyboard=[[B(text=f"{lv['emoji']} {lv['label']}", callback_data=f"ld:{point}:{k}")
                               for k, lv in cfg.levels.items()]])
