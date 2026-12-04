"""Все тексты бота (HTML). Коротко: не больше 3-4 строк на сообщение."""
from __future__ import annotations

from datetime import date
from html import escape

from .config import Config
from .pricing import price_label

WD = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def welcome(cfg: Config) -> str:
    pts = " и ".join(p["short"] for p in cfg.raw["points"])
    return (f"Здравствуйте! Это <b>{escape(cfg.name)}</b>, шиномонтаж на {escape(pts)}.\n"
            "Цена, онлайн-запись, хранение шин.")


def quote_card(q: dict) -> str:
    return (f"<b>{escape(q['title'])}</b>\n{escape(q['hint'])}\n"
            f"<b>{price_label(q)}</b> · <i>{escape(q['note'])}</i>")


def phone(cfg: Config) -> str:
    return f"📞 <b>{escape(cfg.phone)}</b>\nОдин номер для всех точек."


def load_line(cfg: Config, point: dict, level: str) -> str:
    lv = cfg.levels[level]
    return f"{lv['emoji']} {escape(point['short'])}: загрузка {lv['label']} - {escape(lv['hint'].lower())}"


def points(cfg: Config, load: dict[str, str], today: date) -> str:
    rows = []
    for p in cfg.raw["points"]:
        h = p["hours"].get(str(today.weekday()))
        hours = f"сегодня {h[0]}-{h[1]}" if h else "сегодня выходной"
        rows.append(f"📍 <b>{escape(p['address'])}</b> · {hours}\n{load_line(cfg, p, load[p['id']])}")
    rows.append(f"Лучше всего без записи: <b>{escape(cfg.raw['load']['best_time'])}</b>. "
                f"<i>{escape(cfg.raw['hours_note'])}</i>")
    return "\n\n".join(rows)


# --- хранение ---
def ask_set() -> str:
    return "📦 Хранение шин. Что сдаёте?"


def ask_radius() -> str:
    return "Радиус?"


def ask_season() -> str:
    return "Какие шины оставляете?"


def ask_point(cfg: Config) -> str:
    return "На какой точке?"


def storage_summary(cfg: Config, d: dict, tariff: int) -> str:
    return (f"{escape(cfg.sets[d['set']]['name'])} · R{d['radius']} · "
            f"{escape(cfg.seasons[d['season']]['name'].lower())}\n"
            f"📍 {escape(cfg.points[d['point']]['name'])}\n"
            f"<b>≈ {tariff} BYN</b> <i>{escape(cfg.raw['storage']['tariff_note'])}</i>")


def ask_phone() -> str:
    return "Номер телефона для квитанции:"


def _remind_name(cfg: Config, season: str) -> str:
    for w in cfg.raw["storage"]["reminders"].values():
        if w["stored"] == season:
            return w["name"]
    return "сезон"


def receipt(cfg: Config, s) -> str:
    p = cfg.points[s["point"]]
    return (f"✅ Квитанция <b>{s['code']}</b> · место <b>{s['place']}</b>\n"
            f"{escape(cfg.seasons[s['season']]['name'])} R{s['radius']} · {escape(p['name'])} · ≈ {s['tariff']} BYN\n"
            f"Напишу, когда придёт {_remind_name(cfg, s['season'])}.")


def my_storages(cfg: Config, items) -> str:
    if not items:
        return "На хранении ничего нет."
    return "\n".join(f"📦 {s['code']} · место <b>{s['place']}</b> · {escape(cfg.seasons[s['season']]['name'].lower())} "
                     f"R{s['radius']} · {escape(cfg.points[s['point']]['short'])}" for s in items)


def tyres_wait(cfg: Config, kind: str, place: str) -> str:
    return cfg.broadcasts[kind]["storage_text"].format(place=place)


def owner_storage(cfg: Config, s) -> str:
    return (f"📦 Новое хранение · {s['code']}\n"
            f"Место <b>{s['place']}</b> · {escape(cfg.points[s['point']]['short'])} · "
            f"{escape(cfg.seasons[s['season']]['name'].lower())} R{s['radius']}\n"
            f"{escape(s['name'])}, {escape(s['phone'] or 'без телефона')}")


# --- владелец ---
def admin_hello(cfg: Config, n_storage: int, n_clients: int) -> str:
    return f"🛠 Панель владельца\nНа хранении: {n_storage} · база: {n_clients} клиентов"


def storage_list(cfg: Config, items) -> str:
    if not items:
        return "📦 На хранении пусто."
    rows = [f"📦 <b>На хранении: {len(items)}</b>"]
    for s in items:
        rows.append(f"{s['place']} · {escape(cfg.seasons[s['season']]['name'].lower())} R{s['radius']} · "
                    f"{escape(s['name'])}")
    return "\n".join(rows)


def clients_by_season(groups: dict[str, list[str]]) -> str:
    if not groups:
        return "👥 Клиентов пока нет."
    rows = ["👥 <b>Клиенты по сезонам</b>"]
    for season, names in groups.items():
        rows.append(f"<b>{escape(season or 'без сезона')}</b>: {len(names)} - {escape(', '.join(names))}")
    return "\n".join(rows)


def season_menu() -> str:
    return "📣 <b>Старт сезона</b>\nКакой сезон открываем?"


def season_preview(cfg: Config, kind: str, total: int, with_storage: int) -> str:
    return (f"Получат {total} клиентов, из них {with_storage} - «Ваши шины ждут».\n\n"
            f"{escape(cfg.broadcasts[kind]['text'])}")


def broadcast_text(cfg: Config, kind: str) -> str:
    return cfg.broadcasts[kind]["text"]


def season_done(total: int, ok: int, bid: int) -> str:
    return f"📣 Рассылка #{bid}: {ok} из {total} доставлено. Журнал: «📊 Рассылки»."


def broadcast_stats(heads, rows) -> str:
    if not heads:
        return "📊 Рассылок ещё не было."
    out = ["📊 <b>Рассылки</b>"]
    for h in heads:
        out.append(f"#{h['id']} {h['sent_at'][:16].replace('T', ' ')} · {h['kind']}: "
                   f"{h['delivered']}/{h['total']}, «шины ждут» {h['storage_n']}")
    out.append("<b>Журнал последней:</b>")
    out += [f"• {escape(r['name'])}: {'шины ждут' if r['what'] == 'storage' else 'сезон'} - {r['status']}" for r in rows]
    return "\n".join(out)


def load_menu(cfg: Config, load: dict[str, str]) -> str:
    return "🚦 <b>Загрузка сейчас</b> (видна на сайте)\n" + "\n".join(
        load_line(cfg, p, load[p["id"]]) for p in cfg.raw["points"])
