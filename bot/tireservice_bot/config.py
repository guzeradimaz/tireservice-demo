"""config.json (прайс, точки, тарифы хранения, загрузка - всё примерное) + переменные окружения (.env)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = BOT_DIR / "config.json"


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:  # pragma: no cover
        return
    load_dotenv(BOT_DIR / ".env")


@dataclass
class Config:
    raw: dict
    tz: ZoneInfo
    token: str = ""
    admin_ids: set[int] = field(default_factory=set)
    demo_mode: bool = True
    db_path: str = str(BOT_DIR / "data" / "tireservice.db")
    http_host: str = "127.0.0.1"
    http_port: int = 8827

    @property
    def business(self) -> dict:
        return self.raw["business"]

    @property
    def name(self) -> str:
        return self.business["name"]

    @property
    def phone(self) -> str:
        return self.business["phone"]

    @property
    def yclients(self) -> str:
        return self.business["yclients_url"]

    @property
    def points(self) -> dict[str, dict]:
        return {p["id"]: p for p in self.raw["points"]}

    @property
    def vehicles(self) -> dict[str, dict]:
        return {v["id"]: v for v in self.raw["tyre"]["vehicles"]}

    @property
    def radii(self) -> list[int]:
        return [int(r) for r in self.raw["tyre"]["radii"]]

    @property
    def jobs(self) -> dict[str, dict]:
        return {j["id"]: j for j in self.raw["tyre"]["jobs"]}

    @property
    def sets(self) -> dict[str, dict]:
        return {s["id"]: s for s in self.raw["storage"]["sets"]}

    @property
    def seasons(self) -> dict[str, dict]:
        return {s["id"]: s for s in self.raw["storage"]["seasons"]}

    @property
    def levels(self) -> dict[str, dict]:
        return {lv["id"]: lv for lv in self.raw["load"]["levels"]}

    @property
    def broadcasts(self) -> dict[str, dict]:
        return {b["id"]: b for b in self.raw["broadcasts"]}

    def now(self) -> datetime:
        """Местное время без tzinfo: все даты в БД местные."""
        return datetime.now(self.tz).replace(tzinfo=None, second=0, microsecond=0)

    def is_admin(self, user_id: int) -> bool:
        return user_id in self.admin_ids


def parse_config(raw: dict, **env) -> Config:
    return Config(raw=raw, tz=ZoneInfo(raw.get("timezone", "Europe/Minsk")), **env)


def load_config(path: str | Path | None = None) -> Config:
    _load_dotenv()
    path = Path(path or os.getenv("CONFIG_PATH") or DEFAULT_CONFIG)
    raw = json.loads(path.read_text(encoding="utf-8"))
    env = dict(
        token=os.getenv("BOT_TOKEN", ""),
        admin_ids={int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x},
        demo_mode=os.getenv("DEMO_MODE", "1") == "1",
        http_host=os.getenv("HTTP_HOST", "127.0.0.1"),
        http_port=int(os.getenv("HTTP_PORT", "8827")),
    )
    if os.getenv("DB_PATH"):
        env["db_path"] = os.environ["DB_PATH"]
    return parse_config(raw, **env)
