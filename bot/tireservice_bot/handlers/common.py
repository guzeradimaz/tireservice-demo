from __future__ import annotations

from aiogram.filters import Filter
from aiogram.types import CallbackQuery, Message

from ..config import Config


class IsAdmin(Filter):
    async def __call__(self, event: Message | CallbackQuery, cfg: Config) -> bool:
        return bool(event.from_user) and cfg.is_admin(event.from_user.id)


async def edit_or_send(cb: CallbackQuery, text: str, markup=None) -> None:
    """Редактируем сообщение с кнопками, чтобы чат не разрастался; если нельзя - шлём новое."""
    try:
        await cb.message.edit_text(text, reply_markup=markup)
    except Exception:  # noqa: BLE001
        await cb.message.answer(text, reply_markup=markup)
