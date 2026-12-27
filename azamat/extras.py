# -*- coding: utf-8 -*-
"""Напоминания, счёт, сведения о компьютере. Всё без интернета."""
import json
import os
import random
import re
import shutil
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
REMINDERS = os.path.join(HERE, "reminders.json")
NUMBERS = dict(zip("ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать "
                   "четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split(), range(20)))
NUMBERS.update({"одну": 1, "одна": 1, "две": 2, "двадцать": 20, "тридцать": 30, "сорок": 40,
                "пятьдесят": 50, "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90, "сто": 100})
_lock = threading.Lock()


ALARM = re.compile(r"^(?:разбуди(?: меня)?|(?:поставь|заведи|включи|сделай) будильник|будильник)(?: (?:на|в|завтра|утром))* (.+)$")
WAKE = "Подъём"


def number(words, i):
    """(число или None, номер следующего слова)"""
    if i >= len(words):
        return None, i
    if words[i].isdigit():
        return int(words[i]), i + 1
    if words[i] not in NUMBERS:
        return None, i
    value = NUMBERS[words[i]]
    i += 1
    while i < len(words) and words[i] in NUMBERS:
        nxt = NUMBERS[words[i]]
        if (value >= 100 and 0 < nxt < value % 1000 + 100 and value % 100 == 0) or (20 <= value % 100 and value % 10 == 0 and 0 < nxt < 10):
            value += nxt
            i += 1
        else:
            break
    return value, i


def parse_reminder(words, now):
    """(когда, о чём) или None. words идут после слова «напомни»."""
    words = [w for w in words if w != "мне"]
    if not words:
        return None
    if words[0] == "через":
        n, i = number(words, 1)
        unit = words[i] if i < len(words) else ""
        for start, size in (("секунд", 1), ("минут", 60), ("час", 3600)):
            if unit.startswith(start):
                return now + (n or 1) * size, " ".join(words[i + 1:])
        return None
    if words[0] == "в":
        hour, i = number(words, 1)
        if hour is None or hour > 23:
            return None
        if i < len(words) and words[i].startswith("час"):
            i += 1
        minute, j = number(words, i)
        if minute == 0 and words[i] == "ноль":
            extra, k = number(words, j)
            minute, j = (extra or 0), k
        if minute is None:
            minute, j = 0, i
        elif j < len(words) and words[j].startswith("минут"):
            j += 1
        if minute > 59:
            return None
        if j < len(words) and words[j] in ("утра", "ночи", "дня", "вечера"):
            hour += 12 if words[j] in ("дня", "вечера") and hour < 12 else 0
            hour = 0 if words[j] == "ночи" and hour == 12 else hour
            j += 1
        t = time.localtime(now)
        when = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hour, minute, 0, 0, 0, -1))
        if when <= now:
            when += 86400
        return when, " ".join(words[j:])
    return None


def load():
    try:
        with open(REMINDERS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(items):
    with open(REMINDERS, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)


def add(when, text):
    with _lock:
        save(load() + [[when, text]])


def today(now=None):
    """Напоминания на ближайшие сутки одной строкой."""
    now = now or time.time()
    soon = sorted(x for x in load() if now < x[0] < now + 86400)
    return " Напоминания: " + ", ".join("%s %s" % (time.strftime("%H:%M", time.localtime(w)), t or "без названия") for w, t in soon) + "." if soon else ""


def fire_due(say, now=None, pause=20):
    now = now or time.time()
    with _lock:
        items = load()
        due = [x for x in items if x[0] <= now]
        if due:
            save([x for x in items if x[0] > now])
    if due:
        if any(text == WAKE for _, text in due):
            for _ in range(3):  # будильник: звук и слова три раза
                try:
                    import winsound
                    for tone in (880, 1100, 1320) * 3:
                        winsound.Beep(tone, 200)
                except (ImportError, RuntimeError):
                    pass
                say("Подъём! Сейчас " + time.strftime("%H:%M"))
                time.sleep(pause)
            due = [x for x in due if x[1] != WAKE]
    if due:
        say("Напоминаю: " + ". ".join(text or "время пришло" for _, text in due))


def start(say):
    def loop():
        while True:
            fire_due(say)
            time.sleep(5)
    threading.Thread(target=loop, daemon=True).start()


def calculate(words):
    a, i = number(words, 0)
    if a is None or i >= len(words):
        return None
    op = words[i]
    i += 1
    if op in ("умножить", "разделить", "поделить") and i < len(words) and words[i] == "на":
        i += 1
    b, end = number(words, i)
    if b is None or end != len(words):
        return None
    if op == "плюс":
        return a + b
    if op == "минус":
        return a - b
    if op in ("умножить", "на"):
        return a * b
    if op in ("разделить", "поделить"):
        return "на ноль делить нельзя" if b == 0 else round(a / b, 2)
    return None


def memory_percent():
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + \
                   [(n, ctypes.c_ulonglong) for n in ("a", "b", "c", "d", "e", "f", "g")]

    s = Status()
    s.length = ctypes.sizeof(s)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.load


def battery_percent():
    import ctypes
    raw = (ctypes.c_byte * 12)()
    ctypes.windll.kernel32.GetSystemPowerStatus(raw)
    return raw[2] & 0xFF


CHECKLIST = ("Первое: тема и цепляющее начало на три секунды. Второе: короткий сценарий. Третье: запись звука. "
             "Четвёртое: монтаж и субтитры. Пятое: название и обложка. Шестое: описание и хэштеги.")
IDEAS = os.path.join(HERE, "ideas.txt")


def youtube(command, say, open_url):
    """Помощь с роликами. Заметки работают без интернета, сайт YouTube только с интернетом."""
    words = command.split()
    if words[:2] == ["запиши", "идею"] and len(words) > 2:
        with open(IDEAS, "a", encoding="utf-8") as f:
            f.write(" ".join(words[2:]) + "\n")
        say("Идею записал.")
    elif command in ("прочитай идеи", "читай идеи"):
        try:
            with open(IDEAS, encoding="utf-8") as f:
                last = f.read().strip().splitlines()[-5:]
        except OSError:
            last = []
        say(". ".join(last) or "Идей пока нет.")
    elif command in ("чек лист ролика", "план ролика"):
        say(CHECKLIST)
    elif command.startswith(("найди на ютубе ", "найди в ютубе ")):
        open_url("https://www.youtube.com/results?search_query=" + urllib.parse.quote(" ".join(words[3:])))
        say("Ищу. Нужен интернет.")
    else:
        return False
    return True


def handle(command, say):
    """True, если команда выполнена здесь."""
    words = command.split()
    alarm = ALARM.match(command)
    if alarm:
        rest = alarm.group(1).split()
        parsed = parse_reminder(rest if rest[0] == "через" else ["в"] + rest, time.time())
        if parsed:
            add(parsed[0], WAKE)
            say("Разбужу в %s. Компьютер не выключайте." % time.strftime("%H:%M", time.localtime(parsed[0])))
        else:
            say("Скажите, например: разбуди меня в семь тридцать.")
        return True
    if words[0] in ("напомни", "напомнить"):
        parsed = parse_reminder(words[1:], time.time())
        if parsed:
            add(*parsed)
            say("Напомню в " + time.strftime("%H:%M", time.localtime(parsed[0])))
        else:
            say("Скажите, например: напомни через десять минут позвонить.")
        return True
    if command in ("отмени напоминания", "удали напоминания"):
        with _lock:
            save([])
        say("Напоминания удалены.")
        return True
    if command in ("прочитай заметки", "читай заметки"):
        try:
            with open(os.path.join(HERE, "notes.txt"), encoding="utf-8") as f:
                last = f.read().strip().splitlines()[-5:]
        except OSError:
            last = []
        say(". ".join(line.split("  ", 1)[-1] for line in last) or "Заметок пока нет.")
        return True
    if command.startswith("сколько будет "):
        result = calculate(words[2:])
        say("Не смог посчитать." if result is None else "Будет " + str(result))
        return True
    if command in ("сколько места на диске", "сколько свободного места"):
        free = shutil.disk_usage(os.environ.get("SystemDrive", "") + os.sep).free
        say("Свободно %d гигабайт" % (free // 2 ** 30))
        return True
    if command in ("сколько памяти занято", "загрузка памяти"):
        say("Память занята на %d процентов" % memory_percent())
        return True
    if command in ("сколько заряда", "заряд батареи"):
        percent = battery_percent()
        say("Батареи не вижу." if percent > 100 else "Заряд %d процентов" % percent)
        return True
    if command in ("подбрось монетку", "брось монетку"):
        say(random.choice(("Орёл", "Решка")))
        return True
    return False
