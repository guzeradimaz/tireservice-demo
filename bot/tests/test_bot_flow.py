"""Сценарии бота через dispatcher с фейковой сессией: ни одного запроса в Telegram."""
import datetime as dt

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import EditMessageText, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, Contact, Message, Update, User

from tireservice_bot import ops, scheduler
from tireservice_bot.main import build_dispatcher
from tireservice_bot.notifier import run_broadcast, storage_reminders
from tireservice_bot.seed import seed

from .conftest import ADMIN, CLIENT, OTHER


class FakeSession(BaseSession):
    def __init__(self, blocked=()):
        super().__init__()
        self.calls: list[TelegramMethod] = []
        self.blocked = set(blocked)

    async def close(self):
        pass

    async def stream_content(self, *a, **kw):  # pragma: no cover
        yield b""

    async def make_request(self, bot, method, timeout=None):
        if isinstance(method, SendMessage) and method.chat_id in self.blocked:
            raise TelegramForbiddenError(method=method, message="blocked")
        self.calls.append(method)
        if isinstance(method, (SendMessage, EditMessageText)):
            return Message(message_id=len(self.calls), date=dt.datetime.now(),
                           chat=Chat(id=getattr(method, "chat_id", 0) or 0, type="private"), text=method.text)
        return True

    def sent(self, chat_id):
        return [m for m in self.calls if isinstance(m, (SendMessage, EditMessageText)) and m.chat_id == chat_id]

    def texts(self, chat_id):
        return [m.text for m in self.sent(chat_id)]

    def buttons(self, chat_id):
        out = []
        for m in self.sent(chat_id):
            rm = m.reply_markup
            if rm is not None and hasattr(rm, "inline_keyboard"):
                out += [b.callback_data or b.url for row in rm.inline_keyboard for b in row]
        return out


@pytest.fixture
def env(cfg, repo):
    dp = build_dispatcher(cfg, repo)
    s = FakeSession()
    return dp, Bot("123456:" + "A" * 35, session=s), s


def _user(uid):
    return User(id=uid, is_bot=False, first_name=f"U{uid}")


def msg(uid, text=None, contact=None):
    return Update(update_id=1, message=Message(message_id=1, date=dt.datetime.now(), chat=Chat(id=uid, type="private"),
                                               from_user=_user(uid), text=text, contact=contact))


def cb(uid, data):
    m = Message(message_id=5, date=dt.datetime.now(), chat=Chat(id=uid, type="private"), text="x")
    return Update(update_id=2, callback_query=CallbackQuery(id="c", from_user=_user(uid), chat_instance="i", data=data, message=m))


async def feed(dp, bot, *updates):
    for u in updates:
        await dp.feed_update(bot, u)


async def test_start_has_yclients_and_price(env, cfg):
    dp, bot, s = env
    await feed(dp, bot, msg(CLIENT, "/start"), cb(CLIENT, "price"), cb(CLIENT, "veh:car"), cb(CLIENT, "rad:17"),
               cb(CLIENT, "job:swap"))
    assert cfg.yclients in s.buttons(CLIENT)
    card = s.texts(CLIENT)[-1]
    assert "от 62 BYN" in card and "примерно" in card


async def test_phone_is_single_number(env, cfg):
    dp, bot, s = env
    await feed(dp, bot, cb(CLIENT, "phone"))
    t = s.texts(CLIENT)[-1]
    assert cfg.phone in t and cfg.business["phone_sign"] not in t


async def test_points_show_load(env, repo):
    dp, bot, s = env
    repo.set_load("rybalko", "low")
    await feed(dp, bot, cb(CLIENT, "pts"))
    t = s.texts(CLIENT)[-1]
    assert "Рыбалко 17к6" in t and "загрузка низкая" in t and "до 10:00" in t and "загрузка средняя" in t


async def test_storage_flow_receipt_and_owner_note(env, repo):
    dp, bot, s = env
    await feed(dp, bot, cb(CLIENT, "st"), cb(CLIENT, "sset:tyres"), cb(CLIENT, "srad:17"), cb(CLIENT, "sseason:summer"),
               cb(CLIENT, "spt:rybalko"))
    assert "≈ 70 BYN" in s.texts(CLIENT)[-1]
    await feed(dp, bot, cb(CLIENT, "sok"),
               msg(CLIENT, contact=Contact(phone_number="+375291112233", first_name="A", user_id=CLIENT)))
    rec = next(t for t in s.texts(CLIENT) if "Квитанция" in t)
    assert "место <b>R-101</b>" in rec and "весна" in rec
    assert any("Новое хранение" in t and "R-101" in t for t in s.texts(ADMIN))
    await feed(dp, bot, cb(CLIENT, "my"))
    assert "R-101" in s.texts(CLIENT)[-1]
    assert repo.clients()[0]["season"] == "осень 2026"


async def test_spring_reminder_tyres_wait_once(env, repo, cfg):
    dp, bot, s = env
    seed(repo)
    await feed(dp, bot, cb(CLIENT, "st"), cb(CLIENT, "sset:wheels"), cb(CLIENT, "srad:16"),
               cb(CLIENT, "sseason:summer"), cb(CLIENT, "spt:chkalova"), cb(CLIENT, "sok"), msg(CLIENT, "+375291112233"))
    place = repo.storages(CLIENT)[0]["place"]
    assert place == "C-102"  # C-101 у тестового Павла
    # календарь: в декабре окна нет
    assert await scheduler.tick(bot, cfg, repo) == 0
    cfg.now = lambda: dt.datetime(2027, 3, 25, 11, 0)
    assert await scheduler.tick(bot, cfg, repo) == 1  # тестовые клиенты - только отметка, живой - сообщение
    wait = [t for t in s.texts(CLIENT) if "шины ждут" in t]
    assert wait and place in wait[-1] and cfg.yclients in s.buttons(CLIENT)
    assert await scheduler.tick(bot, cfg, repo) == 0  # второй раз за сезон не пишем


async def test_demo_spring_command(env, repo, cfg):
    dp, bot, s = env
    await feed(dp, bot, cb(CLIENT, "st"), cb(CLIENT, "sset:tyres"), cb(CLIENT, "srad:15"),
               cb(CLIENT, "sseason:summer"), cb(CLIENT, "spt:rybalko"), cb(CLIENT, "sok"), msg(CLIENT, "+375291112233"),
               msg(CLIENT, "/demo_spring"))
    assert any("летние шины ждут" in t for t in s.texts(CLIENT))
    assert "отправлено 1" in s.texts(CLIENT)[-1]


async def test_season_broadcast_with_log(env, repo, cfg):
    dp, bot, s = env
    seed(repo)
    repo.upsert_client(CLIENT, "Живой клиент", "+375", 16, "осень 2026")
    await feed(dp, bot, cb(ADMIN, "adm:season"), cb(ADMIN, "bc:spring"))
    preview = s.texts(ADMIN)[-1]
    assert "Получат 6 клиентов, из них 3 - «Ваши шины ждут»" in preview
    await feed(dp, bot, cb(ADMIN, "bcgo:spring"))
    assert any("Сезон летней резины открыт" in t for t in s.texts(CLIENT))
    assert any("6 из 6" in t for t in s.texts(ADMIN))
    await feed(dp, bot, cb(ADMIN, "adm:log"))
    log = s.texts(ADMIN)[-1]
    assert "Андрей (тест): шины ждут - демо: в журнале" in log and "Живой клиент: сезон - доставлено" in log
    assert "«шины ждут» 3" in log
    # после «Старт сезона: весна» календарное напоминание этой весной не дублируется
    cfg.now = lambda: dt.datetime(2026, 3, 25, 11, 0)
    _, items = ops.due_storage_reminders(repo, cfg.now().date())
    assert items == []


async def test_blocked_client_logged_as_error(cfg, repo):
    seed(repo)
    repo.upsert_client(CLIENT, "Живой", "+", 16, "осень 2026")
    bot = Bot("123456:" + "A" * 35, session=FakeSession(blocked={CLIENT}))
    bid, total, ok = await run_broadcast(bot, repo, "autumn", pause=0)
    assert total == 6 and ok == 5
    assert any(r["status"] == "ошибка" for r in repo.broadcast_log(bid))


async def test_admin_storage_clients_load(env, repo):
    dp, bot, s = env
    seed(repo)
    await feed(dp, bot, cb(ADMIN, "adm:st"))
    assert "На хранении: 3" in s.texts(ADMIN)[-1] and "R-101" in s.texts(ADMIN)[-1]
    await feed(dp, bot, cb(ADMIN, "adm:cl"))
    t = s.texts(ADMIN)[-1]
    assert "осень 2026</b>: 3" in t and "весна 2026</b>: 2" in t
    await feed(dp, bot, cb(ADMIN, "adm:load"), cb(ADMIN, "ldp:rybalko"), cb(ADMIN, "ld:rybalko:low"))
    assert repo.load()["rybalko"] == "low" and "На сайте уже обновилось" in s.texts(ADMIN)[-1]


async def test_non_admin_cannot_use_panel(env, repo):
    dp, bot, s = env
    await feed(dp, bot, cb(OTHER, "ld:rybalko:low"), cb(OTHER, "bcgo:spring"))
    assert repo.load()["rybalko"] == "high" and not repo.last_broadcasts()


async def test_demo_admin_reset_and_off(env, repo, cfg):
    dp, bot, s = env
    await feed(dp, bot, msg(OTHER, "/demo_admin"), msg(OTHER, "/demo_reset"))
    assert OTHER in cfg.admin_ids and "Тестовых клиентов: 5, на хранении: 3" in s.texts(OTHER)[-1]
    cfg.demo_mode = False
    await feed(dp, bot, msg(OTHER, "/demo_admin"))
    assert OTHER in cfg.admin_ids  # команда не сработала
