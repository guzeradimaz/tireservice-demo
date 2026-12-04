import json

from .conftest import BOT


def test_public_copy_matches():
    a = json.loads((BOT / "config.json").read_text(encoding="utf-8"))
    b = json.loads((BOT.parent / "public" / "data" / "config.json").read_text(encoding="utf-8"))
    assert a == b, "запустите python -m tireservice_bot.sync_config"
