# -*- coding: utf-8 -*-
"""
build.py — СЛОЙ B: прогон модели DuckDB над снапшотом + СВЕРКА с эталоном.

Сверка (как в боевом проекте) — независимый пересчёт «эталона» и сравнение с витриной.
Если Δ ≠ 0 — где-то потеряли/задвоили строки. Здесь Δ должна быть 0.
"""
import sys
from pathlib import Path

import duckdb

# Windows-консоль (cp1251) ломает не-ASCII вывод — выводим в UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent


def latest_snapshot() -> Path:
    snaps = sorted((ROOT / "data" / "snapshots").glob("*/"))
    if not snaps:
        sys.exit("Нет снапшотов. Сначала: python pipeline/extract.py --run")
    return snaps[-1]


def main():
    snap = latest_snapshot()
    print(f"[build] снапшот: {snap}")

    sql = (ROOT / "pipeline" / "model.sql").read_text(encoding="utf-8")
    con = duckdb.connect()
    con.execute(sql.replace("{snap}", snap.as_posix()))

    # --- Сверка: эталон (пересчёт с нуля) vs витрина ---
    etalon = con.execute(f"""
        SELECT SUM(i.qty * CAST(i.price AS DECIMAL(18,2)))
        FROM read_parquet('{snap.as_posix()}/order_items.parquet') i
        JOIN read_parquet('{snap.as_posix()}/orders.parquet') o USING (order_id)
        WHERE o.status = 'completed'
    """).fetchone()[0]
    mart = con.execute("SELECT SUM(revenue) FROM mart_sales").fetchone()[0]
    delta = mart - etalon
    status = "OK" if delta == 0 else "РАСХОЖДЕНИЕ!"
    print(f"[сверка] эталон={etalon}  витрина={mart}  Δ={delta}  -> {status}")

    # --- Топ-строки витрины ---
    print("\n[выручка по регионам]")
    print(con.execute(
        "SELECT region, SUM(revenue) AS revenue, SUM(margin) AS margin "
        "FROM mart_sales GROUP BY region ORDER BY revenue DESC"
    ).df().to_string(index=False))

    # Сохраняем витрину для бота
    out = ROOT / "data" / "mart_sales.parquet"
    con.execute(f"COPY mart_sales TO '{out.as_posix()}' (FORMAT PARQUET)")
    print(f"\n[build] витрина сохранена: {out}")
    con.close()


if __name__ == "__main__":
    main()
