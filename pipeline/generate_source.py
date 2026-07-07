# -*- coding: utf-8 -*-
"""
generate_source.py — создаёт СИНТЕТИЧЕСКУЮ «боевую» БД (SQLite) как имитацию источника.

В реальном проекте источник — production SQL Server (только чтение). Здесь, чтобы демо
запускалось у любого без доступа к боевым системам, роль источника играет локальный SQLite
со сгенерированными данными. Никаких реальных данных.
"""
import random
import sqlite3
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "source" / "retail.db"

REGIONS = ["Урал", "Поволжье", "Сибирь"]
STORES = [("Магазин-01", "Урал"), ("Магазин-02", "Урал"),
          ("Магазин-03", "Поволжье"), ("Магазин-04", "Поволжье"),
          ("Магазин-05", "Сибирь")]
CATEGORIES = ["Электроника", "Одежда", "Продукты", "Дом"]
STATUSES = ["completed", "completed", "completed", "cancelled", "pending"]  # ~60% completed


def main(seed: int = 42, n_orders: int = 3000):
    random.seed(seed)
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE stores (store_id INTEGER PRIMARY KEY, store_name TEXT, region TEXT);
        CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, cost INTEGER);
        CREATE TABLE orders (order_id INTEGER PRIMARY KEY, store_id INTEGER, order_ts TEXT, status TEXT);
        CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, qty INTEGER, price INTEGER);
        """
    )
    cur.executemany("INSERT INTO stores VALUES (?,?,?)",
                    [(i + 1, n, r) for i, (n, r) in enumerate(STORES)])

    products = []
    for pid in range(1, 41):
        cat = random.choice(CATEGORIES)
        cost = random.randint(100, 5000)          # себестоимость, коп.*100 (целые — без float)
        products.append((pid, f"Товар-{pid:02d}", cat, cost))
    cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products)

    orders, items = [], []
    for oid in range(1, n_orders + 1):
        store_id = random.randint(1, len(STORES))
        month = random.randint(1, 6)              # первое полугодие
        day = random.randint(1, 28)
        ts = f"2026-{month:02d}-{day:02d}"
        status = random.choice(STATUSES)
        orders.append((oid, store_id, ts, status))
        for _ in range(random.randint(1, 4)):
            pid, _, _, cost = random.choice(products)
            price = int(cost * random.uniform(1.2, 2.0))   # цена = себестоимость * наценка
            qty = random.randint(1, 5)
            items.append((oid, pid, qty, price))
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    cur.executemany("INSERT INTO order_items VALUES (?,?,?,?)", items)
    con.commit()
    con.close()
    print(f"Источник создан: {DB}  (заказов: {len(orders)}, позиций: {len(items)})")


if __name__ == "__main__":
    main()
