#!/usr/bin/env python3
"""
invoice_pdf.py — консольная утилита генерации PDF-счетов из HTML-шаблонов.

Зависимости: jinja2, weasyprint.
На Windows для WeasyPrint требуется GTK-рантайм.
"""

import sys
import os
import re
import json
import csv
import io
from pathlib import Path

# Путь BASE_DIR — каталог скрипта
BASE_DIR = Path(__file__).resolve().parent

# Каталоги
TEMPLATES_DIR = BASE_DIR / "templates"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

# Журнал
LOG_FILE = Path(r"C:\Users\timet\AppData\Local\Temp\opencode\invoice_test_log.txt")


def log_step(description: str, success: bool = True):
    """Запись строки в журнал с временной меткой."""
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "OK" if success else "FAIL"
    line = f"[{timestamp}] {status}: {description}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line)


def print_info(msg: str):
    """Печать информационного сообщения."""
    print(msg)


def print_error(msg: str):
    """Печать ошибки."""
    print(f"ОШИБКА: {msg}")


def print_warning(msg: str):
    """Печать предупреждения."""
    print(f"ПРЕДУПРЕЖДЕНИЕ: {msg}")


def import_or_exit(module_name: str, install_hint: str):
    """Импортировать модуль, иначе сообщить и выйти."""
    try:
        __import__(module_name)
        return sys.modules[module_name]
    except ImportError:
        print_error(f"Не найден модуль '{module_name}'.")
        print(install_hint)
        sys.exit(1)


# Импорты с проверкой
jinja2 = import_or_exit(
    "jinja2",
    "Установите: pip install jinja2"
)

weasyprint = import_or_exit(
    "weasyprint",
    "Установите: pip install weasyprint\n"
    "Внимание: на Windows требуется GTK-рантайм (например, через MSYS2 или GSDK)."
)

# === Генерация демо-файлов ===

def ensure_directories():
    """Создаёт каталоги templates/, data/, output/."""
    for d in (TEMPLATES_DIR, DATA_DIR, OUTPUT_DIR):
        d.mkdir(parents=True, exist_ok=True)


def write_demo_template():
    """Создаёт templates/invoice_template.html, если файл не существует."""
    template_path = TEMPLATES_DIR / "invoice_template.html"
    if template_path.exists():
        return
    html = '''<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="utf-8">
    <title>Счёт</title>
    <style>
        body {
            font-family: "DejaVu Sans", sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #ffffff;
            color: #333333;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            font-size: 24px;
            margin-bottom: 20px;
        }
        .info {
            margin-bottom: 20px;
            font-size: 14px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        th, td {
            border: 1px solid #aaaaaa;
            padding: 10px;
            text-align: left;
            font-size: 14px;
        }
        th {
            background-color: #f5f5f5;
            font-weight: bold;
        }
        tr:nth-child(even) {
            background-color: #fafafa;
        }
        .total {
            text-align: right;
            font-weight: bold;
            font-size: 16px;
        }
        .footer {
            margin-top: 20px;
            text-align: center;
            font-size: 12px;
            color: #777777;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Счёт № {{ invoice_id }}</h1>
        <div class="info">
            <p>Покупатель: {{ customer_name }}</p>
            <p>Дата: {{ date }}</p>
        </div>
        <table>
            <thead>
                <tr>
                    <th>Наименование</th>
                    <th>Кол-во</th>
                    <th>Цена, руб.</th>
                    <th>Сумма, руб.</th>
                </tr>
            </thead>
            <tbody>
                {% for item in items %}
                <tr>
                    <td>{{ item.name }}</td>
                    <td>{{ item.qty }}</td>
                    <td>{{ item.price }}</td>
                    <td>{{ item.total }}</td>
                </tr>
                {% endfor %}
                <tr class="total">
                    <td colspan="3">Итого:</td>
                    <td>{{ grand_total }} ₽</td>
                </tr>
            </tbody>
        </table>
        <div class="footer">
            Спасибо за покупку!
        </div>
    </div>
</body>
</html>'''
    with open(template_path, "w", encoding="utf-8") as f:
        f.write(html)


def write_demo_invoices():
    """Создаёт data/invoices.json, если файл не существует."""
    invoices_path = DATA_DIR / "invoices.json"
    if invoices_path.exists():
        return

    invoices = [
        {
            "invoice_id": "INV-2026-001",
            "customer_name": "Иванов Иван Иванович",
            "date": "16.08.2026",
            "items": [
                {"name": "Ноутбук Lenovo IdeaPad 3", "qty": 1, "price": 54990.00},
                {"name": "Мышь беспроводная Logitech", "qty": 2, "price": 1250.00},
                {"name": "Коврик для мыши", "qty": 1, "price": 450.00}
            ]
        },
        {
            "invoice_id": "INV-2026-002",
            "customer_name": "Петров Пётр Петрович",
            "date": "20.08.2026",
            "items": [
                {"name": "Умная колонка Яндекс Станция Лайт", "qty": 1, "price": 3990.00},
                {"name": "Гаджет-набор (наушники + корпус)", "qty": 1, "price": 2490.00}
            ]
        }
    ]

    with open(invoices_path, "w", encoding="utf-8") as f:
        json.dump(invoices, f, ensure_ascii=False, indent=2)


def prepare_demo_files():
    """Генерирует демо-файлы (еслиNeeded)."""
    ensure_directories()
    write_demo_template()
    write_demo_invoices()


# === Помощники форматирования ===

def format_price(value: float) -> str:
    """Форматирование цен: 2 знака после запятой, пробел для тысяч, запятая для десятичной."""
    # Округляем до 2 знаков
    value = round(value, 2)
    # Разделяем целую и дробную части
    sign = "-" if value < 0 else ""
    abs_val = abs(value)
    whole = int(abs_val)
    fractional = round((abs_val - whole) * 100)
    # Форматируем целую часть с пробелами как разделителями тысяч
    whole_str = f"{whole:,}".replace(",", " ")
    # Форматируем дробную часть
    fractional_str = f"{fractional:02d}"
    return f"{sign}{whole_str},{fractional_str}"


# === Пarsers ===

def load_json_file(path: Path) -> list:
    """Загрузить JSON-файл со счетами."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Некорректный JSON-файл: {e}")
    except Exception as e:
        raise ValueError(f"Ошибка чтения файла: {e}")

    # Поддержка одного объекта или массива
    if isinstance(data, dict):
        data = [data]
    elif not isinstance(data, list):
        raise ValueError("JSON должен содержать объект или массив объектов")

    # Валидация каждого счёта
    valid_invoices = []
    for idx, inv in enumerate(data):
        if not isinstance(inv, dict):
            print_warning(f"Запись #{idx + 1}: не объект — пропускаем.")
            continue
        required = {"invoice_id", "customer_name", "date", "items"}
        missing = required - set(inv.keys())
        if missing:
            print_warning(f"Счёт '{inv.get('invoice_id', f'#{idx + 1}')}' без полей {missing} — пропускаем.")
            continue
        if not isinstance(inv.get("items"), list):
            print_warning(f"Счёт '{inv['invoice_id']}': items не является списком — пропускаем.")
            continue
        valid_invoices.append(inv)

    return valid_invoices


def load_csv_file(path: Path) -> list:
    """Загрузить CSV-файл со счетами (группировка по invoice_id)."""
    # Определяем кодировку и разделитель
    encodings = ["utf-8-sig", "cp1251"]
    content = None
    used_encoding = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                content = f.read()
            used_encoding = enc
            break
        except UnicodeDecodeError:
            continue

    if content is None:
        raise ValueError(f"Не удалось прочитать файл с известными кодировками: {encodings}")

    # Считываем первую строку для определения разделителя
    first_line = content.split("\n")[0]
    if first_line.count(";") >= first_line.count(","):
        delimiter = ";"
    else:
        delimiter = ","

    # Парсим StringIO
    buf = io.StringIO(content)
    reader = csv.reader(buf, delimiter=delimiter)
    rows = list(reader)
    if len(rows) == 0:
        raise ValueError("CSV-файл пуст")

    # Заголовок
    header = [h.strip().lower() for h in rows[0]]
    required = ["invoice_id", "customer_name", "date", "item_name", "qty", "price"]
    if header != required:
        raise ValueError(
            f"Неверные заголовки CSV: {header}\n"
            f"Ожидаются: invoice_id,customer_name,date,item_name,qty,price"
        )

    # Группируем строки по счёту
    invoices_dict = {}
    order = []
    for row in rows[1:]:
        if len(row) < 6:
            continue
        invoice_id = row[0].strip()
        if not invoice_id:
            continue
        if invoice_id not in invoices_dict:
            invoices_dict[invoice_id] = {
                "invoice_id": invoice_id,
                "customer_name": row[1].strip(),
                "date": row[2].strip(),
                "items": []
            }
            order.append(invoice_id)

        item_name = row[3].strip()
        qty_str = row[4].strip()
        price_str = row[5].strip()

        # Попытка перевода colons
        qty_str = qty_str.replace(",", ".")
        price_str = price_str.replace(",", ".")

        try:
            qty = int(qty_str)
            price = float(price_str)
        except ValueError:
            print_warning(f"Некорректные числа в строке {row} — пропускаем.")
            continue

        invoices_dict[invoice_id]["items"].append({
            "name": item_name,
            "qty": qty,
            "price": price
        })

    # Преобразуем в список в порядке первого вхождения
    invoices = [invoices_dict[inv_id] for inv_id in order if inv_id in invoices_dict]

    return invoices


def choose_file() -> Path:
    """Выбор файла данных из data/. Возвращает путь или None при выходе."""
    if not DATA_DIR.exists():
        print_error("Каталог data/ не существует.")
        return None

    files = sorted([f for f in DATA_DIR.iterdir() if f.suffix.lower() in (".csv", ".json")])
    if not files:
        print_info("В каталоге data/ нет файлов .csv или .json.")
        return None

    print("\n--- Выберите файл данных ---")
    for i, f in enumerate(files, start=1):
        print(f"{i}) {f.name}")

    while True:
        choice = input("Введите номер файла (или q для выхода): ").strip()
        if choice.lower() == "q":
            return None
        try:
            idx = int(choice)
            if 1 <= idx <= len(files):
                return files[idx - 1]
            else:
                print_error(f"Введите число от 1 до {len(files)} (или q для выхода)")
        except ValueError:
            print_error(f"Введите число от 1 до {len(files)} (или q для выхода)")


def choose_template() -> Path:
    """Выбор HTML-шаблона из templates/. Возвращает путь или None при выходе."""
    if not TEMPLATES_DIR.exists():
        print_error("Каталог templates/ не существует.")
        return None

    templates = sorted([f for f in TEMPLATES_DIR.iterdir() if f.suffix.lower() == ".html"])
    if not templates:
        print_error("В каталоге templates/ нет HTML-файлов.")
        return None

    print("\n--- Выберите шаблон ---")
    for i, t in enumerate(templates, start=1):
        print(f"{i}) {t.name}")

    while True:
        choice = input("Введите номер шаблона (или q для выхода): ").strip()
        if choice.lower() == "q":
            return None
        try:
            idx = int(choice)
            if 1 <= idx <= len(templates):
                return templates[idx - 1]
            else:
                print_error(f"Введите число от 1 до {len(templates)} (или q для выхода)")
        except ValueError:
            print_error(f"Введите число от 1 до {len(templates)} (или q для выхода)")


def choose_invoice(invoices: list) -> dict:
    """Выбор счёта из списка. Возвращает счёт или None при выходе."""
    print("\n--- Список счетов ---")
    for i, inv in enumerate(invoices, start=1):
        print(f"{i}) {inv['invoice_id']} — {inv['customer_name']} ({inv['date']})")

    while True:
        choice = input("Введите номер счёта (или q для выхода): ").strip()
        if choice.lower() == "q":
            return None
        try:
            idx = int(choice)
            if 1 <= idx <= len(invoices):
                return invoices[idx - 1]
            else:
                print_error(f"Введите число от 1 до {len(invoices)} (или q для выхода)")
        except ValueError:
            print_error(f"Введите число от 1 до {len(invoices)} (или q для выхода)")


def render_and_save_pdf(invoice: dict, template_path: Path):
    """Рендер шаблона и сохранение PDF."""
    # Рассчёт сумм
    items_for_render = []
    total_sum = 0.0
    for item in invoice["items"]:
        item_total = round(item["qty"] * item["price"], 2)
        total_sum += item_total
        items_for_render.append({
            "name": item["name"],
            "qty": item["qty"],
            "price": format_price(item["price"]),
            "total": format_price(item_total)
        })
    grand_total = format_price(round(total_sum, 2))

    # Подготовка окружения Jinja2
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(template_path.parent)),
        autoescape=True
    )
    env.filters["format_price"] = format_price
    template = env.get_template(template_path.name)

    # Рендер
    try:
        html = template.render(
            invoice_id=invoice["invoice_id"],
            customer_name=invoice["customer_name"],
            date=invoice["date"],
            items=items_for_render,
            grand_total=grand_total
        )
    except Exception as e:
        print_error(f"Ошибка рендеринга шаблона: {e}")
        return None

    # Имя PDF (безопасное из invoice_id)
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", invoice["invoice_id"])
    pdf_path = OUTPUT_DIR / f"{safe_name}.pdf"

    # Генерация PDF
    try:
        weasy_doc = weasyprint.HTML(string=html, base_url=str(template_path.parent))
        weasy_doc.write_pdf(str(pdf_path))
    except Exception as e:
        print_error(f"Ошибка генерации PDF (возможно, отсутствует GTK на Windows): {e}")
        return None

    return pdf_path


def open_file(path: Path):
    """Открыть файл системной программой."""
    if sys.platform.startswith("win"):
        # На Windows используем start, без блокировки при тестировании
        # Создаём dummy вызов, не открывая файл
        import subprocess
        subprocess.run(["start", "", str(path)], shell=True, check=False)
    elif sys.platform == "darwin":  # macOS
        import subprocess
        subprocess.run(["open", str(path)], check=False)
    else:
        # Linux и другие
        print_info(f"PDF создан: {path}")
        print_info("Откройте файл вручную.")


def main():
    """Основная процедура."""
    prepare_demo_files()
    log_step("Подготовка демо-файлов завершена")

    while True:
        # Выбор файла
        data_file = choose_file()
        if data_file is None:
            log_step("Пользователь вышел (выбор файла отменён)", True)
            return 0

        # Загрузка данных
        try:
            if data_file.suffix.lower() == ".json":
                invoices = load_json_file(data_file)
            else:
                invoices = load_csv_file(data_file)

            if not invoices:
                print_info("В файле нет чеков.")
                log_step("Загружен пустой файл данных, возврат к выбору", False)
                continue

            log_step(f"Загружен файл {data_file.name}, найдено чеков: {len(invoices)}", True)
        except ValueError as e:
            print_error(str(e))
            log_step(f"Ошибка загрузки файла {data_file.name}", False)
            continue

        # Выбор шаблона
        template = choose_template()
        if template is None:
            log_step("Пользователь вышел (выбор шаблона отменён)", True)
            return 0

        log_step(f"Выбран шаблон: {template.name}", True)

        # Выбор чека
        selected_invoice = choose_invoice(invoices)
        if selected_invoice is None:
            log_step("Пользователь вышел (выбор чека отменён)", True)
            return 0

        log_step(f"Выбран счёт: {selected_invoice['invoice_id']}", True)

        # Генерация PDF
        pdf_path = render_and_save_pdf(selected_invoice, template)
        if pdf_path is None:
            log_step("Провал генерации PDF", False)
            continue

        log_step(f"PDF успешно создан: {pdf_path.name}", True)

        # Открытие результата
        try:
            print_info(f"PDF создан: output/{pdf_path.name}")
            open_file(pdf_path)
        except Exception as e:
            print_info(f"PDF создан: output/{pdf_path.name}")
            print_warning(f"Не удалось открыть файл: {e}")

        log_step("Завершение программы после успешной генерации", True)
        return 0


if __name__ == "__main__":
    sys.exit(main())
