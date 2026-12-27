# -*- coding: utf-8 -*-
"""Диктовка: всё сказанное записывается в файл на рабочем столе."""
import os
import re
import time

import places

START = re.compile(r"^(?:(?:начни|начать|начинай|включи|запиши|записывай|пиши|новая|давай) )*(?:под )?диктовк\w*$|^(?:записывай|пиши) за мной$|^(?:пиши|записывай) под диктовку$")
STOP = re.compile(r"(?:^| )(?:конец диктовки|стоп диктовка|закончи диктовку|хватит диктовать|останови диктовку|диктовка окончена|заверши диктовку)$")
BACK = re.compile(r"^(?:зачеркни|сотри|удали|убери) (?:последнее|последнюю строку|это)$")
MARKS = (("восклицательный знак", "!"), ("вопросительный знак", "?"), ("двоеточие", ":"), ("точка", "."), ("запятая", ","))


def marks(text):
    """«привет запятая мир точка» -> «Привет, мир.»"""
    for word, mark in MARKS:
        text = re.sub(r"\s*\b%s\b" % word, mark, text)
    text = re.sub(r"\s*\b(?:новая строка|с новой строки|новый абзац)\b\s*", "\n", text)
    return re.sub(r"(^|[.!?\n]\s*)([а-яёa-z])", lambda m: m.group(1) + m.group(2).upper(), text)


class Dictation:
    def __init__(self, assistant):
        self.a, self.path, self.lines, self.on, self.heard_at = assistant, "", [], False, 0

    def start(self):
        folder = (places.desktops() or [os.path.dirname(os.path.abspath(__file__))])[0]
        self.path = os.path.join(folder, time.strftime("Диктовка %d.%m %H-%M-%S.txt"))
        self.lines, self.on, self.heard_at = [], True, time.time()
        self.a.actions.system.say("Диктуйте. Чтобы закончить, скажите: конец диктовки.")

    def write(self):
        with open(self.path, "w", encoding="utf-8-sig") as f:
            f.write("\n".join(self.lines) + "\n")

    def add(self, text):
        """Очередная фраза. Имя помощника в начале не записываем."""
        text = " ".join(text.split())
        self.heard_at = time.time()
        ended = STOP.search(text)
        body = text[:ended.start()].strip() if ended else text
        body = re.sub(r"(?:^| )%s$" % re.escape(self.a.wake), "", body) if ended else body
        if BACK.match(body):
            print("Убрал:", self.lines.pop() if self.lines else "ничего")
        elif body:
            self.lines.append(marks(body))
        try:
            if self.lines:
                self.write()
        except OSError as error:
            self.on = False
            self.a.actions.system.say("Не получилось записать файл.")
            print(error)
            return
        if ended:
            self.on = False
            count = sum(len(x.split()) for x in self.lines)
            if count:
                self.a.last_item = self.path
            self.a.actions.system.say("Записал, слов: %d. Файл на рабочем столе. Скажите: открой диктовку." % count if count else "Ничего не записал.")

    def handle(self, command, opener):
        if START.match(command):
            self.start()
            return True
        if re.match(r"^(?:открой|покажи) (?:мою |последнюю )?диктовку$", command):
            if self.path and os.path.exists(self.path):
                self.a.actions.system.say("Открываю." if opener([self.path]) else "Не получилось открыть.")
            else:
                self.a.actions.system.say("Диктовки пока нет. Скажите: начни диктовку.")
            return True
        return False
