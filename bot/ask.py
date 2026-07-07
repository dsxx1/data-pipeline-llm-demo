# -*- coding: utf-8 -*-
"""
ask.py — СЛОЙ B: «бот». Отвечает на вопрос по витрине, беря формулу из каталога метрик.

Здесь маппинг «вопрос -> метрика» простой (по ключевым словам) — чтобы демо работало
без API-ключа. В боевом проекте на этом месте LLM: он читает metrics_catalog.yaml
(семантический слой) и сам строит SQL, НЕ выдумывая формулы. Каталог — «заземление» модели.

Запуск:  python bot/ask.py "выручка по регионам"
         python bot/ask.py "маржа по категориям"
"""
import sys
from pathlib import Path

import duckdb
import yaml

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
MART = ROOT / "data" / "mart_sales.parquet"
CATALOG = ROOT / "catalog" / "metrics_catalog.yaml"

METRIC_WORDS = {
    "revenue":   ["выручк", "revenue", "продаж", "оборот"],
    "margin":    ["маржа", "маржу", "margin", "прибыл"],
    "avg_check": ["чек", "средн"],
    "units":     ["штук", "количеств", "units", "шт"],
}
DIM_WORDS = {"region": ["регион"], "category": ["категор"], "month": ["месяц", "период"]}


def pick(q, table, default):
    q = q.lower()
    for key, words in table.items():
        if any(w in q for w in words):
            return key
    return default


def main():
    if not MART.exists():
        sys.exit("Нет витрины. Сначала: python run.py  (или pipeline/build.py)")
    q = " ".join(sys.argv[1:]) or "выручка по регионам"

    catalog = {m["key"]: m for m in yaml.safe_load(CATALOG.read_text(encoding="utf-8"))["metrics"]}
    metric = pick(q, METRIC_WORDS, "revenue")
    dim = pick(q, DIM_WORDS, "region")
    m = catalog[metric]

    sql = (f"SELECT {dim}, {m['sql']} AS \"{m['name']}\" "
           f"FROM read_parquet('{MART.as_posix()}') GROUP BY {dim} ORDER BY 2 DESC")

    print(f"Вопрос : {q}")
    print(f"Метрика: {m['name']} ({m['unit']}) — формула из каталога: {m['sql']}")
    print(f"Разрез : {dim}")
    print(f"SQL    : {sql}\n")
    print(duckdb.sql(sql).df().to_string(index=False))


if __name__ == "__main__":
    main()
