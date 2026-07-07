# -*- coding: utf-8 -*-
"""
run.py — сквозной прогон демо: генерация источника -> извлечение -> витрина -> вопрос боту.
Один файл, чтобы проверить весь конвейер одной командой:  python run.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}


def step(title, *args):
    print(f"\n{'='*70}\n# {title}\n{'='*70}", flush=True)
    subprocess.run([PY, *args], cwd=ROOT, check=True, env=ENV)


def main():
    step("1/4 Генерация синтетического источника", "pipeline/generate_source.py")
    step("2/4 Извлечение источника -> Parquet-снапшот (read-only)", "pipeline/extract.py", "--run")
    step("3/4 Витрина DuckDB + сверка с эталоном", "pipeline/build.py")
    step("4/4 Вопрос боту (формула из каталога)", "bot/ask.py", "маржа по категориям")
    print("\nГотово. Попробуй: python bot/ask.py \"средний чек по месяцам\"")


if __name__ == "__main__":
    main()
