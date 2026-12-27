# -*- coding: utf-8 -*-
"""Ваши названия: «запомни ссылку как мой канал», «запомни эту папку как работа». Хранится только на этом компьютере."""
import difflib
import os
import re
import time

import learn

KEEP = re.compile(r"^(?:запомни|запомнить|сохрани)(?: мне)?(?: эту| этот| это| этого)? "
                  r"(ссылк\w|адрес|название|чат|группу|группа|канал|папку|песню|музыку|файл)"
                  r"(?: (?:как|под названием|под именем|и назови)(?: ее| его)? (.+))?$")
FORGET = re.compile(r"^(?:забудь|удали из памяти) (?:ссылку|чат|группу|канал|папку|песню|музыку|файл|название) (.+)$")
LIST = re.compile(r"^(?:что|какие (?:ссылки|чаты|названия)) ты (?:запомнил|сохранил|помнишь)$")
OPEN = re.compile(r"^(?:открой|открыть|открывай|зайди|зайти|перейди|запусти|включи|поставь)(?: мне)?(?: в| на)? (.+)$")
TELEGRAM = re.compile(r"^(?:https?://)?(?:www\.)?(?:t|telegram)\.me/(.+)$", re.I)


def link(text):
    """Адрес из скопированного текста или пустая строка. Ссылки Телеграма открываем сразу в программе."""
    text = (text or "").strip()
    if not text or len(text) > 500 or re.search(r"\s", text):
        return ""
    if re.match(r"^@[A-Za-z]\w{3,}$", text):
        return "tg://resolve?domain=" + text[1:]
    found = TELEGRAM.match(text)
    if found:
        parts = found.group(1).split("?")[0].strip("/").split("/")
        if parts[0] == "s" and len(parts) > 1:
            parts = parts[1:]
        if parts[0].startswith("+") or parts[0] == "joinchat" and len(parts) > 1:
            invite = parts[0].lstrip("+") if parts[0].startswith("+") else parts[1]
            return "tg://join?invite=" + invite if re.match(r"^[\w-]+$", invite) else ""
        if parts[0] == "c" and len(parts) > 2 and parts[1].isdigit() and parts[-1].isdigit():
            return "tg://privatepost?channel=%s&post=%s" % (parts[1], parts[-1])
        return "tg://resolve?domain=" + parts[0] if re.match(r"^[A-Za-z]\w{3,}$", parts[0]) else ""
    return text if re.match(r"^https?://[^\s\"'<>]+$", text) else ""


def short(name):
    return " ".join(w for w in name.split() if w not in ("в", "на", "телеграме", "телеграм", "чат", "группу", "папку", "песню"))


class Saved:
    def __init__(self, assistant, config):
        self.a = assistant
        self.items = dict(config.get("saved", {}))  # название: {"kind": link | chat | file, "to": ..., "title": ...}
        self.chats = list(config.get("chats", []))  # названия чатов, которые уже открывали

    def write(self):
        items, chats = dict(self.items), list(self.chats)
        try:
            learn.update(lambda config: config.update(saved=items, chats=chats))
        except (OSError, ValueError) as error:
            print("Не получилось сохранить:", error)

    def put(self, name, kind, to):
        self.items[name] = {"kind": kind, "to": to}
        self.write()
        self.a.actions.system.say("Запомнил. Теперь говорите: %s %s." % ("включи" if kind == "file" and os.path.isfile(to) else "открой", name))

    def saw(self, title):
        """Чат открылся: его точное название пригодится, когда расслышим неточно."""
        if title and title not in self.chats:
            self.chats = ([title] + self.chats)[:60]
            self.write()

    def find(self, name):
        """Запомненное название, похожее на сказанное, или None."""
        name = short(name)
        if len(name) < 3 or not self.items:
            return None
        known = {short(k): k for k in self.items}
        near = difflib.get_close_matches(name, known, 1, 0.8)
        return known[near[0]] if near else None

    def opened(self, command):
        """Что из запомненного просят открыть."""
        asked = OPEN.match(command)
        return self.find(asked.group(1)) if asked else None

    def mine(self, command):
        return bool(KEEP.match(command) or FORGET.match(command) or LIST.match(command) or self.opened(command))

    def handle(self, command, opener):
        say = self.a.actions.system.say
        if self.mine(command):
            self.a.follow_until = time.time() + 20  # дальше можно без имени
        keep = KEEP.match(command)
        if keep:
            self.remember(keep.group(1), keep.group(2) or "")
            return True
        forget = FORGET.match(command)
        if forget:
            name = self.find(forget.group(1))
            if name:
                del self.items[name]
                self.write()
            say("Забыл " + name if name else "Такого названия я не запоминал.")
            return True
        if LIST.match(command):
            for name, item in self.items.items():
                print("  %s: %s" % (name, item.get("title") or item["to"]))
            say("Я запомнил: %s." % ", ".join(list(self.items)[:8]) if self.items else
                "Пока ничего. Скопируйте ссылку и скажите: запомни ссылку как мой канал.")
            return True
        name = self.opened(command)
        if not name:
            return False
        item = self.items[name]
        if item["kind"] == "chat" or item["to"].startswith("tg:"):
            self.a.inside.run("chat", name, "telegram")
        elif item["kind"] == "link":
            if not self.a.actions.system.online():
                say("Сейчас нет интернета.")
            else:
                say("Открываю." if opener([item["to"]]) else "Не получилось открыть.")
        elif not os.path.exists(item["to"]):
            say("Файл или папку %s перенесли или удалили." % name)
        elif os.path.isdir(item["to"]):
            self.a.show_folder(item["to"], "", opener)
        else:
            self.a.play_file(item["to"], opener)
        return True

    def remember(self, what, name):
        say, a = self.a.actions.system.say, self.a
        if what in ("чат", "группу", "группа", "канал"):
            title = a.inside.chat_title("telegram")
            if title:
                self.put(name or " ".join(re.findall(r"\w+", title.lower().replace("ё", "е"))), "chat", title)
                return
            what = "ссылку"  # названия не видно: может быть, скопировали ссылку
        if what in ("папку", "песню", "музыку", "файл"):
            path = a.last_folder if what == "папку" else a.last_item
            if not path:
                say("Сначала откройте её через меня." if what != "файл" else "Сначала откройте его через меня.")
            elif not name:
                say("Скажите ещё название, например: запомни эту %s как любимая." % ("папку" if what == "папку" else "песню"))
            else:
                self.put(name, "file", path)
            return
        copied = a.actions.system.clipboard()
        address = link(copied)
        if not address and what == "название" and 2 < len(copied.strip()) < 80 and "\n" not in copied.strip():
            self.put(name or " ".join(re.findall(r"\w+", copied.lower().replace("ё", "е"))), "chat", copied.strip())
        elif not address:
            say("Не вижу ссылку. Сначала скопируйте её, потом скажите: запомни ссылку как мой канал.")
        elif not name:
            say("Скажите ещё название, например: запомни ссылку как мой канал.")
        else:
            self.put(name, "link", address)
