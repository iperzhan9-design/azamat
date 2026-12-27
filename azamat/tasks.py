# -*- coding: utf-8 -*-
"""Список дел: «запомни ...», а при запуске помощник напоминает. Без интернета."""
import datetime
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "tasks.json")
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
PLAN = re.compile(r"^(?:(?:скажи|расскажи|какой|дай|мой|покажи) )*план на (?:сегодня|день|сегодняшний день)$")
ORDINALS = "первое второе третье четвертое пятое шестое седьмое восьмое девятое десятое".split()


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def save(items):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def today():
    return datetime.date.today()


def due():
    return [t for t in load() if t["date"] <= today().isoformat()]


def listing():
    items = due()
    if not items:
        return "На сегодня дел нет."
    return "Надо сделать: " + ". ".join(
        "%s: %s" % (ORDINALS[i] if i < len(ORDINALS) else "ещё", t["text"]) for i, t in enumerate(items))


def greeting(owner):
    now = today()
    hello = "Здравствуйте, %s." % owner if owner else "Здравствуйте."
    return "%s Сегодня %d %s. %s" % (hello, now.day, MONTHS[now.month - 1], listing())


def plan(owner):
    return greeting(owner).replace("Здравствуйте", "План на день", 1) if not owner else greeting(owner)


def handle(command, say):
    words = command.split()
    if words[0] in ("запомни", "запомнить"):
        rest = words[1:]
        date = today()
        if rest[:2] == ["на", "завтра"] or rest[:1] == ["завтра"]:
            date += datetime.timedelta(days=1)
            rest = rest[2:] if rest[0] == "на" else rest[1:]
        elif rest[:2] == ["на", "сегодня"] or rest[:1] == ["сегодня"]:
            rest = rest[2:] if rest[0] == "на" else rest[1:]
        while rest[:1] in (["что"], ["надо"]):
            rest = rest[1:]
        if not rest:
            say("Скажите, что запомнить.")
        else:
            save(load() + [{"text": " ".join(rest), "date": date.isoformat()}])
            say("Запомнил.")
        return True
    if command in ("что у меня на сегодня", "что надо сделать", "какие дела", "какие у меня дела", "мои дела"):
        say(listing())
        return True
    if words[0] in ("сделал", "сделано", "выполнил", "удали", "убери"):
        items, shown = load(), due()
        if command in ("удали все дела", "убери все дела"):
            save([])
            say("Список дел очищен.")
            return True
        for i, word in enumerate(ORDINALS[:len(shown)]):
            if word in words:
                items.remove(shown[i])
                save(items)
                say("Убрал: " + shown[i]["text"])
                return True
    return False
