"""Копирует bot/config.json в public/data/config.json (сайт и эмулятор бота читают ту же копию).

  python -m tireservice_bot.sync_config
"""
import shutil

from .config import BOT_DIR, DEFAULT_CONFIG

TARGET = BOT_DIR.parent / "public" / "data" / "config.json"

if __name__ == "__main__":
    shutil.copyfile(DEFAULT_CONFIG, TARGET)
    print(f"copied -> {TARGET}")
