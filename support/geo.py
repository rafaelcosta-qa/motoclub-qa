"""Distância entre um pino e a cidade em que ele diz estar.

`data/municipios.csv` traz os municípios brasileiros com latitude e longitude (códigos e nomes do IBGE,
base pública kelvins/municipios-brasileiros, licença MIT).
"""
from __future__ import annotations

import csv
import functools
import math
import re
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "municipios.csv"


def normalize(name: str | None) -> str:
    """'São  Luís' e 'sao luis' são a mesma cidade: o cadastro é digitado por gente."""
    plain = unicodedata.normalize("NFD", name or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", plain).strip()


@functools.lru_cache(maxsize=1)
def _cities() -> dict[tuple[str, str], tuple[float, float]]:
    with DATA.open(encoding="utf-8") as f:
        return {(normalize(r["nome"]), r["uf"]): (float(r["lat"]), float(r["lng"])) for r in csv.DictReader(f)}


def city_center(city: str | None, uf: str | None) -> tuple[float, float] | None:
    return _cities().get((normalize(city), (uf or "").strip().upper()))


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    (lat1, lng1), (lat2, lng2) = ((math.radians(v) for v in p) for p in (a, b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))
