"""HTTP API для сайта (FastAPI): конфиг, цена «от», текущая загрузка точек. Своей записи нет - запись в YClients."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import pricing
from .config import Config
from .db import Repo


class QuoteIn(BaseModel):
    vehicle: str
    radius: int
    job: str


def create_app(cfg: Config, repo: Repo, bot=None) -> FastAPI:
    app = FastAPI(title=f"{cfg.name} API", docs_url=None, redoc_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

    @app.get("/api/health")
    def health():
        return {"ok": True, "name": cfg.name}

    @app.get("/api/config")
    def config():
        return cfg.raw

    @app.post("/api/quote")
    def quote(q: QuoteIn):
        try:
            return pricing.tyre_quote(cfg, q.vehicle, q.radius, q.job)
        except (KeyError, ValueError) as exc:
            raise HTTPException(422, f"bad params: {exc}") from exc

    @app.get("/api/load")
    def load():
        """Загрузка точек: меняет владелец в боте (🚦 Загрузка), сайт показывает «Сейчас загрузка: ...»."""
        cur = repo.load()
        return {"best_time": cfg.raw["load"]["best_time"],
                "points": {pid: {"level": lv, **cfg.levels[lv]} for pid, lv in cur.items()}}

    return app
