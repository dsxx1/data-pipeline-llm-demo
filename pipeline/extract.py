# -*- coding: utf-8 -*-
"""
extract.py — СЛОЙ A (ИЗВЛЕЧЕНИЕ). Тонкая read-only выгрузка источника в Parquet-снапшот.

Принцип (как в боевом проекте):
  • Источник трогаем ТОЛЬКО на чтение (SQLite открыт в режиме mode=ro).
  • Тянем таблицы КАК ЕСТЬ, без JOIN/фильтров — вся логика ниже, в DuckDB (слой B).
  • Каждый SELECT печатается ДО запуска. По умолчанию --dry-run: в базу НЕ ходим.
  • Данные складываются в датированный снапшот data/snapshots/<дата>/.

Так аналитика работает поверх локальных копий и физически не может навредить источнику.
"""
import argparse
import datetime as dt
import sqlite3
import sys
from pathlib import Path

import duckdb
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source" / "retail.db"

# Тонкое извлечение: таблицы как есть.
QUERIES = {
    "stores":      "SELECT store_id, store_name, region FROM stores",
    "products":    "SELECT product_id, name, category, cost FROM products",
    "orders":      "SELECT order_id, store_id, order_ts, status FROM orders",
    "order_items": "SELECT order_id, product_id, qty, price FROM order_items",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="выполнить (иначе dry-run: только печать SQL)")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="метка снапшота YYYY-MM-DD")
    args = ap.parse_args()

    snap = ROOT / "data" / "snapshots" / args.date
    print(f"[extract] режим: {'RUN' if args.run else 'DRY-RUN'} | снапшот: {snap}")

    con = sqlite3.connect(f"file:{SRC}?mode=ro", uri=True) if args.run else None
    if args.run:
        snap.mkdir(parents=True, exist_ok=True)

    for name, sql in QUERIES.items():
        print(f"\n--- {name} ---\n{sql}")
        if args.run:
            df = pd.read_sql(sql, con)                         # noqa: F841 (используется duckdb ниже)
            out = (snap / f"{name}.parquet").as_posix()
            duckdb.sql(f"COPY (SELECT * FROM df) TO '{out}' (FORMAT PARQUET)")
            print(f"    -> {out}  ({len(df)} строк)")

    if con:
        con.close()
        print(f"\n[extract] готово: {snap}")
    else:
        print("\n[extract] dry-run — источник не тронут. Запусти с --run, чтобы выгрузить.")


if __name__ == "__main__":
    main()
