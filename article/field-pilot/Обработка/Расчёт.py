"""Локальная обработка первых попыток по протоколу занятия с CAD-моделью."""
import argparse
import csv
import hashlib
import html
import itertools
import posixpath
import re
import shutil
import statistics
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from zipfile import BadZipFile, ZipFile

HERE = Path(__file__).resolve().parent
MATERIALS = HERE.parent / "Материалы"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
ORDERS = ("Случаи → правило", "Правило → случаи")
CARDS = ("Каретка", "Архив")
FORMS = ("А", "Б")
CELLS = list(itertools.product(FORMS, ORDERS, CARDS))
K = ["К" + str(i) for i in range(1, 9)]
MASTER = ["Код", "Ступень", "Пакет", "Порядок", "Ранний текст", "Исполнение", "Входная проба", "Минут до сдачи", "Помощь", "Сбой", "Файл получен", "Пояснение получено"]
RATER = ["Код", "Исполнение"] + K + ["Сумма", "Комментарий"]
PLAN = ["Номер пакета", "Порядок", "До сдачи", "После сдачи", "Исполнение"]
RESOLVE = ["Код", "Исполнение", "Признак", "Эксперт 1", "Эксперт 2", "Решение", "Основание"]
MISSING = {"", "нд", "н/д", "na", "нет данных"}
DASH = "НД"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path, headers):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter=";")
        require(next(rows, None) == headers, f"{path.name}: проверьте заголовки и разделитель «;».")
        result = []
        for n, row in enumerate(rows, 2):
            if not any(cell.strip() for cell in row):
                continue
            require(len(row) == len(headers), f"{path.name}, строка {n}: неверное число полей.")
            result.append([v.strip() for v in row])
        return result


def workbook_rows(path, title, headers, skip=()):
    # Read values as entered; ignore the pre-filled sum formula in examiner books.
    with ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        selected = next((s for s in wb.iter(X + "sheet") if s.get("name") == title), None)
        require(selected is not None, f"{path.name}: нет листа «{title}».")
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        link = next(s for s in rels if s.get("Id") == selected.get(R + "id"))
        target = posixpath.normpath(posixpath.join("xl", link.get("Target"))).lstrip("/")
        shared_path = "xl/sharedStrings.xml"
        strings = []
        if shared_path in z.namelist():
            strings = ["".join(t.text or "" for t in s.iter(X + "t")) for s in ET.fromstring(z.read(shared_path))]
        sheet = ET.fromstring(z.read(target))
        rows = []
        found_header = False
        for row in sheet.iter(X + "row"):
            n = int(row.get("r"))
            values = [""] * len(headers)
            for cell in row.findall(X + "c"):
                address = cell.get("r")
                letters = re.fullmatch(r"([A-Z]+)[0-9]+", address).group(1)
                if len(letters) != 1:
                    continue
                j = ord(letters) - ord("A")
                if j >= len(headers) or (n > 1 and j in skip):
                    continue
                loc = f"{path.name}, «{title}», {address}"
                require(cell.find(X + "f") is None, f"{loc}: в исходном поле нужно значение, а не формула.")
                typ = cell.get("t", "n")
                raw = cell.findtext(X + "v", "")
                if typ == "s":
                    require(raw.isdigit() and int(raw) < len(strings), f"{loc}: повреждён индекс текста.")
                    raw = strings[int(raw)]
                elif typ == "inlineStr":
                    raw = "".join(t.text or "" for t in cell.iter(X + "t"))
                else:
                    require(typ in {"n", "str", "b", "d"}, f"{loc}: недопустимый тип ячейки.")
                values[j] = raw.strip()
            if n == 1:
                require(values == headers, f"{path.name}, «{title}»: структура столбцов отличается от шаблона.")
                found_header = True
            elif any(values):
                rows.append((n, values))
        require(found_header, f"{path.name}: не найдена строка заголовка.")
        return rows


def score(value, where):
    if value.casefold() in MISSING:
        return None
    require(value in {"0", "1", "0.0", "1.0"}, f"{where}: ожидается 0, 1 или НД, получено «{value}».")
    return int(float(value))


def status(value, where):
    token = value.casefold()
    if token in MISSING:
        return None
    require(token in {"да", "нет", "0", "1"}, f"{where}: ожидается «да», «нет» или НД.")
    return token in {"да", "1"}


def read_plan(path):
    rows = read_csv(path, PLAN)
    require(len(rows) == 24 and all(row[0].isdigit() for row in rows), "В плане требуется 24 нумерованных пакета.")
    ordered = sorted(rows, key=lambda r: int(r[0]))
    fingerprint = hashlib.sha256("\n".join(";".join(row) for row in ordered).encode()).hexdigest()
    require(fingerprint == "39228507e93a5a3b1be57250cd3bf409a7720d34269d7317c60185c1e8c341fc", "Распределение пакетов отличается от опубликованного плана этой версии.")
    return {int(number): (form, order, card) for number, order, card, _, form in rows}


def read_people(path, plan):
    people = {}
    slots = set()
    for n, r in workbook_rows(path, "Координатор", MASTER):
        where = f"Координатор, строка {n}"
        code, stage, slot, order, card, form, entry, raw_minutes, help_note, incident, file_in, text_in = r
        require(code and slot.isdigit() and int(slot) in plan, f"{where}: обязательны код фактически начавшейся работы и номер пакета 1–24.")
        require(code not in people and int(slot) not in slots, f"{where}: повтор кода или номера пакета.")
        cell = plan[int(slot)]
        require(all(not actual or actual == expected for actual, expected in zip((form, order, card), cell)), f"{where}: исполнение, порядок или ранний текст расходится с пакетом {slot}.")
        minutes = None
        if raw_minutes.casefold() not in MISSING:
            require(re.fullmatch(r"\d+(?:[.,]\d+)?", raw_minutes) is not None, f"{where}: время задают неотрицательным числом минут.")
            minutes = float(raw_minutes.replace(",", "."))
        file_in, text_in = status(file_in, where), status(text_in, where)
        both = False if False in (file_in, text_in) else (True if file_in and text_in else None)
        on_time = False if both is False else (minutes <= 40 if both is True and minutes is not None else None)
        people[code] = dict(slot=int(slot), cell=cell, stage=stage, minutes=minutes, file=file_in, text=text_in,
                            both=both, on_time=on_time, help=help_note, incident=incident, entry=entry)
        slots.add(int(slot))
    return people


def read_rater(path, people):
    rows = {}
    for n, values in workbook_rows(path, "Независимая оценка", RATER, skip=(10,)):
        code, form = values[:2]
        where = f"{path.parent.name}/{path.name}, строка {n}"
        require(code in people and code not in rows, f"{where}: незарегистрированный или повторный код «{code}».")
        person = people[code]
        require(form == person["cell"][0], f"{where}: исполнение расходится с назначением для «{code}».")
        marks = [score(value, f"{where}, {key}") for key, value in zip(K, values[2:10])]
        material = [person["text"], person["file"], person["text"], person["text"]] + [person["file"]] * 4
        for key, grade, present in zip(K, marks, material):
            require(grade is None or present is not False, f"{where}, {key}: оценка выставлена при явной отметке об отсутствии необходимого материала.")
        rows[code] = (marks, values[2:10])
    return rows


def read_decisions(path, people, r1, r2):
    result = {}
    for n, row in enumerate(read_csv(path, RESOLVE), 2):
        code, form, key, s1, s2, s, why = row
        # An exported worklist may contain pending rows. Still check both original ratings.
        where = f"Согласование, строка {n}"
        require(code in people and form == people[code]["cell"][0] and key in K, f"{where}: проверьте код, исполнение и признак.")
        i = K.index(key)
        a = r1[code][0][i] if code in r1 else None
        b = r2[code][0][i] if code in r2 else None
        require(a is not None and b is not None and a != b, f"{where}: требуется первоначальная пара с расхождением.")
        require((score(s1, where), score(s2, where)) == (a, b), f"{where}: исходная пара оценок изменилась.")
        require((code, key) not in result, f"{where}: повторное решение для «{code}», {key}.")
        if not s:
            require(not why, f"{where}: есть основание, укажите решение или НД.")
            result[code, key] = ("", "")
        else:
            require(bool(why), f"{where}: укажите основание решения.")
            result[code, key] = (score(s, where), why)
    return result


def fmt(value):
    if value is None:
        return DASH
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, (Fraction, float)):
        return f"{float(value):.3f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(value)


def safe_text(value):
    text = fmt(value)
    # Keep free-text fields literal when CSV files are opened in a spreadsheet.
    if isinstance(value, str) and text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def write_csv(path, headers, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        out = csv.writer(stream, delimiter=";")
        out.writerow(headers)
        out.writerows([safe_text(v) for v in row] for row in rows)


def summarize(folder, people, r1, r2, decisions):
    cells = {c: [] for c in CELLS}
    comparisons = [Counter() for _ in K]
    cases, initials, pending, resolution_log = [], [], [], []
    for code, p in sorted(people.items(), key=lambda item: item[1]["slot"]):
        form = p["cell"][0]
        grades = []
        for idx, key in enumerate(K):
            count = comparisons[idx]
            pair = []
            raw = []
            statuses = []
            for name, ratings in (("1", r1), ("2", r2)):
                mark, original = (ratings[code][0][idx], ratings[code][1][idx]) if code in ratings else (None, "")
                state = "Оценено" if mark is not None else "Указано НД"
                if not original:
                    state = "Не внесено (ячейка)" if code in ratings else "Не внесено (нет строки)"
                pair.append(mark)
                raw.append(original)
                statuses.append(state)
                if mark is None:
                    count[("empty" if not original else "explicit") + name] += 1
            a, b = pair
            accepted, why = None, ""
            if a is None or b is None:
                count["missing"] += 1
                state = "Неполная пара"
            elif a == b:
                count["agree"] += 1
                accepted, state = a, "Совпали"
            else:
                count["diff"] += 1
                accepted, why = decisions.get((code, key), ("", ""))
                if why:
                    state = "Согласовано" if accepted is not None else "Согласовано НД"
                    resolution_log.append([code, form, key, a, b, accepted, why])
                else:
                    state, accepted = "Требует согласования", None
                    pending.append([code, form, key, a, b, "", ""])
            grades.append(accepted)
            initials.append([code, form, key, raw[0], statuses[0], raw[1], statuses[1], accepted, state, why])
        short = sum(grades[2:6]) if None not in grades[2:6] else None
        full = sum(grades) if None not in grades else None
        cells[p["cell"]].append((p, short, full))
        cases.append([code, p["slot"], *p["cell"], p["stage"], p["entry"], p["file"], p["text"], p["minutes"], p["on_time"], p["help"], p["incident"], *grades, short, full])

    concordance = []
    for key, count in zip(K, comparisons):
        denominator = count["agree"] + count["diff"]
        rate = Fraction(count["agree"], denominator) if denominator else None
        concordance.append([key, count["agree"], denominator, rate, count["diff"], count["missing"], count["empty1"], count["explicit1"], count["empty2"], count["explicit2"]])

    group_rows = []
    means = {}
    for cell, items in cells.items():
        group = [p for p, _, _ in items]
        fulls = [full for _, _, full in items if full is not None]
        shorts = [short for _, short, _ in items if short is not None]
        times = [p["minutes"] for p in group if p["both"] is True and p["minutes"] is not None]
        known = sum(p["on_time"] is not None for p in group)
        on_time = sum(p["on_time"] is True for p in group)
        means[cell] = Fraction(sum(fulls), 3) if len(fulls) == 3 else None
        group_rows.append([*cell, len(group), sum(p["file"] is True for p in group), sum(p["text"] is True for p in group),
                           sum(p["both"] is True for p in group), sum(p["both"] is False for p in group), sum(p["both"] is None for p in group),
                           on_time, known, len(group) - known, Fraction(on_time, len(group)) if len(group) else None,
                           len(times), statistics.median(times) if times else None, len(shorts), len(fulls), len(group)-len(fulls), means[cell]])
    contrasts = []
    for form in FORMS:
        m = [means[form, o, c] for o in ORDERS for c in CARDS]
        d1 = m[0]-m[1] if None not in m[:2] else None
        d2 = m[2]-m[3] if None not in m[2:] else None
        contrasts.append([form, d1, d2, d1-d2 if d1 is not None and d2 is not None else None])
    overall = None if any(c[3] is None for c in contrasts) else (contrasts[0][3] + contrasts[1][3]) / 2
    contrasts.append(["Среднее А и Б", None, None, overall])

    group_header = ["Исполнение", "Порядок", "Ранний текст", "Начали", "Есть файл", "Есть пояснение", "Есть оба", "Хотя бы один не сдан", "Комплектность неизвестна",
                    "В срок подтверждено", "Срок известен", "Срок неизвестен", "Подтверждено в срок / начали", "Время известно для полного комплекта", "Медиана минут для полного комплекта",
                    "Есть T (0–4)", "Есть итог (0–8)", "Нет итога (0–8)", "Средний 0–8 при 3 полных"]
    agreement_header = ["Признак", "Совпадений", "Доступных пар", "Доля совпадений", "Разногласий", "Неполных пар", "Э1 не внесено", "Э1 указано НД", "Э2 не внесено", "Э2 указано НД"]
    contrast_header = ["Исполнение", "Раннее минус позднее (сначала случаи)", "Раннее минус позднее (сначала правило)", "Разность контрастов"]
    write_csv(folder/"Группы.csv", group_header, group_rows)
    write_csv(folder/"Согласие.csv", agreement_header, concordance)
    write_csv(folder/"Контрасты.csv", contrast_header, contrasts)
    write_csv(folder/"Первичные_и_итоговые.csv", ["Код", "Исполнение", "Признак", "Эксперт 1", "Статус эксперта 1", "Эксперт 2", "Статус эксперта 2", "Принято", "Статус", "Основание"], initials)
    write_csv(folder/"Попытки.csv", ["Код","Пакет","Исполнение","Порядок","Ранний текст","Ступень","Входная проба","Файл","Пояснение","Минут до сдачи","В срок","Помощь","Сбой",*K,"T (0–4)","Итог (0–8)"], cases)
    write_csv(folder/"Согласование_к_заполнению.csv", RESOLVE, resolution_log + pending)

    def table(header, rows):
        th = "".join("<th>"+html.escape(x)+"</th>" for x in header)
        tr = "".join("<tr>"+"".join("<td>"+html.escape(fmt(v))+"</td>" for v in row)+"</tr>" for row in rows)
        return "<div><table><thead><tr>"+th+"</tr></thead><tbody>"+tr+"</tbody></table></div>"

    short_labels = ["Форма","Порядок","Ранний текст","Начали","Оба материала","В срок","Срок неизвестен","Полный балл"]
    page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Первая попытка — отчёт пилота</title><style>body{font:16px/1.48 system-ui,sans-serif;max-width:1100px;margin:3rem auto;padding:0 1rem;color:#192636}h1,h2{line-height:1.15}h2{margin-top:2rem}div{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:left;border-bottom:1px solid #cbd6d7;padding:.45rem}th{background:#e1eceb}p{max-width:82ch}</style>"""
    page += "<h1>Пилот занятия по параметризации</h1><p>Зарегистрировано первых попыток: "+str(len(people))+" из 24 предусмотренных пакетов. Пар оценок, ожидающих согласования: "+str(len(pending))+".</p>"
    page += "<h2>Первая сдача</h2><p>В срок — файл и пояснение готовы к 40-й минуте самостоятельной работы. Долю подтверждённых в срок среди начавших сопровождает число работ без сведений о сроке. В полном CSV также приведены доступность материалов, медиана времени и все знаменатели.</p>"
    page += table(short_labels, [[r[i] for i in (0,1,2,3,6,9,11,16)] for r in group_rows])
    page += "<h2>Согласие экспертов до обсуждения</h2><p>Доля равна числу совпадений, делённому на число пар с двумя исходными оценками 0/1. НД означает, что значение не определено.</p>"+table(agreement_header, concordance)
    page += "<h2>Различие по полной шкале 0–8</h2><p>В каждой ячейке нужны три полные работы. Итог — среднее двух разностей по исполнениям с равными весами. При таком числе работ сравнение носит описательный характер.</p>"+table(contrast_header, contrasts)
    page += "<p>Соседние CSV-файлы содержат исходные оценки, основания согласования, сведения по попыткам и группам.</p></html>"
    (folder/"Отчёт.html").write_text(page, encoding="utf-8")
    return len(people), len(pending)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--материалы", type=Path, default=MATERIALS)
    p.add_argument("--согласование", type=Path, default=HERE/"Согласование.csv")
    p.add_argument("--выход", type=Path, default=HERE/"Результаты")
    args = p.parse_args()
    coordinator = args.материалы / "Координатор"
    plan = read_plan(coordinator/"Пакеты_24_слота.csv")
    people = read_people(coordinator/"Пустая_ведомость.xlsx", plan)
    raters = [read_rater(args.материалы/f"Эксперт_{n}"/"Пустой_бланк_оценивания.xlsx", people) for n in (1,2)]
    decisions = read_decisions(args.согласование, people, *raters)
    args.выход.mkdir(exist_ok=True, parents=True)
    stage = Path(tempfile.mkdtemp(dir=args.выход, prefix=".подготовка_"))
    try:
        count, pending = summarize(stage, people, *raters, decisions)
        target = args.выход/(datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")+"_"+stage.name[-4:])
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    print(f"Зарегистрировано попыток: {count}. Ожидают согласования: {pending}.")
    print(target/"Отчёт.html")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, BadZipFile, ET.ParseError) as exc:
        sys.exit(f"Расчёт остановлен. Проверьте исходные файлы. {exc}")
