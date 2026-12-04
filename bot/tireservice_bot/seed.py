"""Демо-данные: 5 тестовых клиентов из config.json (seed_clients), у троих шины на хранении."""
from __future__ import annotations

from .db import Repo
from .pricing import storage_tariff


def seed(repo: Repo) -> int:
    cfg = repo.cfg
    for c in cfg.raw["seed_clients"]:
        repo.upsert_client(c["id"], c["name"], c["phone"], c["radius"], c["season"], c["last"], is_test=True)
        st = c.get("storage")
        if st:
            repo.add_storage(user_id=c["id"], name=c["name"], phone=c["phone"], point=st["point"], set_kind=st["set"],
                             radius=c["radius"], season=st["season"],
                             tariff=storage_tariff(cfg, c["radius"], st["set"]))
    return len(cfg.raw["seed_clients"])


def seed_if_empty(repo: Repo) -> int:
    if repo.clients():
        return 0
    return seed(repo)
