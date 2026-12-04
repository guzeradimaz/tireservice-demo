"""SQLite: клиенты (база для сезонных рассылок), хранение шин, журнал рассылок, загрузка точек."""
from __future__ import annotations

import os
import random
import sqlite3
import string

from .config import Config

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
  user_id INTEGER PRIMARY KEY, name TEXT, phone TEXT, radius INTEGER, season TEXT DEFAULT '',
  last_note TEXT DEFAULT '', is_test INTEGER DEFAULT 0, subscribed INTEGER DEFAULT 1, created TEXT
);
CREATE TABLE IF NOT EXISTS storages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, user_id INTEGER, name TEXT, phone TEXT,
  point TEXT, place TEXT, set_kind TEXT, radius INTEGER, season TEXT, tariff INTEGER,
  status TEXT DEFAULT 'stored', reminded_for TEXT DEFAULT '', created TEXT
);
CREATE TABLE IF NOT EXISTS broadcasts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, text TEXT, sent_at TEXT, total INTEGER, delivered INTEGER,
  storage_n INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS broadcast_log (
  broadcast_id INTEGER, user_id INTEGER, name TEXT, what TEXT, status TEXT
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""


class Repo:
    def __init__(self, cfg: Config, path: str | None = None):
        self.cfg = cfg
        path = path or cfg.db_path
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # --- клиенты ---
    def upsert_client(self, user_id: int, name: str, phone: str = "", radius: int | None = None,
                      season: str = "", note: str = "", is_test: bool = False) -> None:
        r = self.db.execute("SELECT 1 FROM clients WHERE user_id=?", (user_id,)).fetchone()
        if r is None:
            self.db.execute("INSERT INTO clients(user_id,name,phone,radius,season,last_note,is_test,created) "
                            "VALUES(?,?,?,?,?,?,?,?)",
                            (user_id, name, phone, radius, season, note, int(is_test), self.cfg.now().isoformat()))
        else:
            self.db.execute("UPDATE clients SET name=?, phone=COALESCE(NULLIF(?,''),phone), radius=COALESCE(?,radius), "
                            "season=COALESCE(NULLIF(?,''),season), last_note=COALESCE(NULLIF(?,''),last_note) "
                            "WHERE user_id=?", (name, phone, radius, season, note, user_id))
        self.db.commit()

    def clients(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM clients WHERE subscribed=1 ORDER BY created, user_id").fetchall()

    def set_subscribed(self, user_id: int, on: bool) -> None:
        self.db.execute("UPDATE clients SET subscribed=? WHERE user_id=?", (int(on), user_id))
        self.db.commit()

    # --- хранение ---
    def _code(self) -> str:
        while True:
            c = "TS-" + "".join(random.choices(string.digits, k=4))
            if not self.db.execute("SELECT 1 FROM storages WHERE code=?", (c,)).fetchone():
                return c

    def next_place(self, point: str) -> str:
        p = self.cfg.points[point]
        n = self.db.execute("SELECT COUNT(*) FROM storages WHERE point=?", (point,)).fetchone()[0]
        return f"{p['prefix']}-{int(self.cfg.raw['storage']['first_place']) + n}"

    def add_storage(self, *, user_id, name, phone, point, set_kind, radius, season, tariff) -> sqlite3.Row:
        cur = self.db.execute(
            "INSERT INTO storages(code,user_id,name,phone,point,place,set_kind,radius,season,tariff,created) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (self._code(), user_id, name, phone, point, self.next_place(point), set_kind, int(radius), season, tariff,
             self.cfg.now().isoformat()))
        self.db.commit()
        return self.storage(cur.lastrowid)

    def storage(self, sid: int) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM storages WHERE id=?", (sid,)).fetchone()

    def storages(self, user_id: int | None = None, status: str = "stored") -> list[sqlite3.Row]:
        if user_id is None:
            return self.db.execute("SELECT * FROM storages WHERE status=? ORDER BY point, place", (status,)).fetchall()
        return self.db.execute("SELECT * FROM storages WHERE status=? AND user_id=? ORDER BY id",
                               (status, user_id)).fetchall()

    def mark_reminded(self, sid: int, tag: str) -> None:
        self.db.execute("UPDATE storages SET reminded_for=? WHERE id=?", (tag, sid))
        self.db.commit()

    # --- загрузка точек ---
    def load(self) -> dict[str, str]:
        out = dict(self.cfg.raw["load"]["default"])
        for r in self.db.execute("SELECT key, value FROM settings WHERE key LIKE 'load:%'"):
            out[r["key"][5:]] = r["value"]
        return out

    def set_load(self, point: str, level: str) -> None:
        if point not in self.cfg.points or level not in self.cfg.levels:
            raise ValueError(f"{point}/{level}")
        self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (f"load:{point}", level))
        self.db.commit()

    # --- рассылки ---
    def log_broadcast(self, kind: str, text: str, results: list[tuple[int, str, str, str]]) -> int:
        delivered = sum(1 for *_, s in results if s != "ошибка")
        storage_n = sum(1 for _, _, what, _ in results if what == "storage")
        cur = self.db.execute("INSERT INTO broadcasts(kind,text,sent_at,total,delivered,storage_n) VALUES(?,?,?,?,?,?)",
                              (kind, text, self.cfg.now().isoformat(), len(results), delivered, storage_n))
        self.db.executemany("INSERT INTO broadcast_log VALUES(?,?,?,?,?)", [(cur.lastrowid, *r) for r in results])
        self.db.commit()
        return cur.lastrowid

    def broadcast_log(self, bid: int) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM broadcast_log WHERE broadcast_id=?", (bid,)).fetchall()

    def last_broadcasts(self, n: int = 5) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM broadcasts ORDER BY id DESC LIMIT ?", (n,)).fetchall()

    def clear(self) -> None:
        self.db.executescript("DELETE FROM clients; DELETE FROM storages; DELETE FROM broadcasts; "
                              "DELETE FROM broadcast_log; DELETE FROM settings;")
        self.db.commit()
