"""public/data/engine.js должен считать так же, как Python (нужен node)."""
import json
import shutil
import subprocess
from datetime import date

import pytest

from tireservice_bot import pricing

from .conftest import BOT

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
ENGINE = BOT.parent / "public" / "data" / "engine.js"


def js(expr: str):
    code = (f"const TS=require({json.dumps(str(ENGINE))});const cfg=require({json.dumps(str(BOT / 'config.json'))});"
            f"console.log(JSON.stringify({expr}))")
    return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)


def test_tyre_matrix_matches(cfg):
    out = js("cfg.tyre.vehicles.flatMap(v=>cfg.tyre.radii.flatMap(r=>cfg.tyre.jobs.map(j=>"
             "[v.id,r,j.id,TS.tyreQuote(cfg,v.id,r,j.id).total])))")
    assert len(out) == 4 * 10 * 3
    for v, r, j, total in out:
        assert pricing.tyre_quote(cfg, v, r, j)["total"] == total, (v, r, j)


def test_storage_matches(cfg):
    out = js("cfg.tyre.radii.flatMap(r=>cfg.storage.sets.map(s=>[r,s.id,TS.storageTariff(cfg,r,s.id)]))")
    for r, s, price in out:
        assert pricing.storage_tariff(cfg, r, s) == price


def test_window_matches(cfg):
    days = ["2027-03-19", "2027-03-20", "2027-04-30", "2027-05-01", "2026-10-10", "2026-11-30", "2026-12-07"]
    out = js("[" + ",".join(f"TS.reminderWindow(cfg,new Date({d[:4]},{int(d[5:7]) - 1},{int(d[8:])}))" for d in days) + "]")
    assert out == [pricing.reminder_window(cfg, date.fromisoformat(d)) for d in days]
