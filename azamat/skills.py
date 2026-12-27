# -*- coding: utf-8 -*-
"""Обучение голосом: одна фраза запускает несколько команд подряд. Хранится только на этом компьютере."""
import difflib
import re
import threading
import time

import learn
import understand

RECORD = re.compile(r"^(?:научись|научи себя|учись|выучи|запомни|новая|создай)(?: (?:новую|новой|новая))? ?(?:задач[уаеи]|команд[уаеы])?"
                    r"(?: (?:под названием|как|которая называется))?(?: (.+))?$")
LEARN_WORD = re.compile(r"^(?:научись|научи себя|учись|выучи)\b|^(?:запомни|новая|создай)(?: новую)? (?:задач|команд)")
WHEN = re.compile(r"^(?:запомни )?(?:когда|если) (?:я )?(?:тебе )?(?:скажу|говорю|попрошу) (.+)$")
MEANS = re.compile(r"^(?:запомни )?(?:слово|слова|фраза|фразу) (.+?) (?:это )?(?:значит|означает) (.+)$")
THIS = re.compile(r"^(?:(?:если|когда) я (?:тебе )?(?:говорю|скажу) (?:эту команду|это|так|такое)|(?:при|по) этой команде|на эту команду|это значит|это означает|"
                  r"эта команда значит)(?: (?:то|ты|что|тогда|должен|будешь|делай|сделай|надо|нужно))* (.+)$")
NEXT = re.compile(r" (?:а |и )?(?:потом|затем|после этого|дальше) ")
LIST = re.compile(r"^(?:чему ты (?:научился|научилась)|что ты выучил|что ты умеешь сам|(?:какие|покажи) (?:мои )?(?:задачи|команды)(?: ты)?(?: выучил| знаешь)?)$")
FORGET = re.compile(r"^(?:забудь|удали|разучись)(?: делать)? (?:задачу |команду )?(.+)$")
SHOW = re.compile(r"^(?:что делает|покажи|как ты делаешь) (?:задачу |задача |команду |команда )(.+)$")
DONE = re.compile(r"^(?:готово|все готово|все|это все|конец|сохрани|запомни|закончил|закончили|хватит)$")
DROP = re.compile(r"^(?:отмена|отмени|не надо|забудь|стоп)$")
BACK = re.compile(r"^(?:убери|удали|отмени) (?:последн\w+|последний шаг|этот шаг)$")
DO = re.compile(r"^(?:сделай|открой|выполни|выполняй|начни|запусти|включи|делай|давай) (?:задачу |команду )?")
NEVER = ("да", "нет", "стоп", "хватит", "готово", "выключись", "отмена")


class Skills:
    def __init__(self, assistant, config):
        self.a = assistant
        self.known = {k: list(v) for k, v in config.get("skills", {}).items()}
        self.name, self.steps, self.until = None, [], 0  # что сейчас учим
        self.worker, self.cancel = None, threading.Event()

    def write(self):
        known = dict(self.known)
        learn.update(lambda config: config.update(skills=known))

    # --- выполнение ---
    def running(self):
        return bool(self.worker and self.worker.is_alive() and not self.cancel.is_set())

    def inside(self):
        return threading.current_thread() is self.worker

    def stop(self):
        was = self.running()
        self.cancel.set()
        return was

    def find(self, command):
        """Название выученной задачи, которую просят выполнить, или None."""
        if not self.known or not command or self.inside():
            return None
        short = DO.sub("", command)
        for text in (command, short):
            if text in self.known:
                return text
        near = difflib.get_close_matches(command, self.known, 1, 0.8) or difflib.get_close_matches(short, self.known, 1, 0.8)
        return near[0] if near and not self.a.sure_without_skills(command) else None

    def mine(self, command):
        return bool(self.name is not None or LEARN_WORD.match(command) or WHEN.match(command) or MEANS.match(command)
                    or THIS.match(command) and self.a.last_unknown
                    or LIST.match(command) or SHOW.match(command) or self.find(command))

    def run(self, name, opener):
        self.cancel.set()
        if self.worker and self.worker.is_alive():
            self.worker.join(2)
        self.cancel = threading.Event()
        cancel, steps, say = self.cancel, list(self.known[name]), self.a.actions.system.say

        def work():
            for i, step in enumerate(steps):
                if cancel.is_set():
                    return
                print("Шаг %d из %d: %s" % (i + 1, len(steps), step))
                self.a.inside.failed = False
                try:
                    self.a.handle(self.a.wake + " " + step, opener)
                except Exception as error:
                    print("Не получилось:", error)
                    self.a.actions.problem = "Шаг не выполнился."
                until = time.time() + 90
                while time.time() < until and not cancel.is_set() and (self.a.inside.busy() or self.asking()):
                    cancel.wait(0.2)
                if cancel.is_set():
                    return
                if self.asking() or self.a.actions.problem or self.a.inside.failed:
                    say("Остановился на шаге %d: %s." % (i + 1, step))  # дальше может пойти не туда
                    return
                if i + 1 < len(steps):
                    cancel.wait(2.5 if step.split()[0] in ("открой", "зайди", "запусти") else 0.8)
            print("Задача выполнена:", name)
        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def asking(self):
        return bool(self.a.question and time.time() < self.a.question[3]) or bool(self.a.actions.pending and time.time() < self.a.actions.pending[1])

    # --- обучение ---
    def can(self, step):
        """Умеет ли он выполнить такой шаг."""
        a = self.a
        return bool(step) and bool(a.sure_without_skills(step) or a.inside.plan(step) or a.does_more(step))

    def save(self, name, steps):
        say = self.a.actions.system.say
        if name in NEVER or len(name) < 3:
            say("Такое название не подойдёт, придумайте другое.")
            return
        self.known[name] = steps
        self.write()
        say("Выучил. Скажите: %s, и я сделаю %s." % (name, "это" if len(steps) == 1 else "все шаги, их " + str(len(steps))))

    def recording(self):
        if self.name is not None and time.time() > self.until:
            self.name, self.steps = None, []
            print("Обучение прервано: долго не было команд.")
        return self.name is not None

    def record(self, command, woke, opener):
        """Идёт обучение: команды выполняются и запоминаются. True: фраза разобрана."""
        say = self.a.actions.system.say
        if DROP.match(command) and not self.a.inside.busy():
            self.name, self.steps = None, []
            say("Хорошо, не запоминаю.")
            return True
        if self.name == "":
            if len(command) > 2 and (woke or len(command.split()) <= 5):
                self.name, self.until = command, time.time() + 300
                say("Учу: %s. Говорите команды по одной. В конце скажите: готово." % command)
            return True
        if DONE.match(command):
            name, steps = self.name, self.steps
            self.name, self.steps = None, []
            if steps:
                self.save(name, steps)
            else:
                say("Вы не назвали ни одной команды.")
            return True
        if BACK.match(command):
            say("Убрал: " + self.steps.pop() if self.steps else "Шагов ещё нет.")
            return True
        if not self.can(command):
            if woke:
                say("Этого я не понял и не записал. Скажите по-другому.")
            return True
        self.steps.append(command)
        self.until = time.time() + 300
        print("Записал шаг %d: %s" % (len(self.steps), command))
        return False  # дальше команда выполняется как обычно

    def split(self, text):
        """«работа открой хром потом открой телеграм» -> («работа», [шаги]) или None."""
        words = text.split()
        for i in range(1, len(words)):
            name, rest = words[:i], words[i:]
            if name[-1] in ("то", "сделай", "делай", "сразу", "сначала", "ты"):
                name = name[:-1]
            if rest[0] in ("то", "сделай", "делай", "сразу", "сначала", "ты"):
                continue
            steps = [s.strip() for s in NEXT.split(" ".join(rest)) if s.strip()]
            if name and steps and understand.canon(steps[0])[1] and all(self.can(s) for s in steps):
                return " ".join(name), steps
        return None

    def handle(self, command, opener):
        say = self.a.actions.system.say
        if self.inside():
            return False
        this, missed = THIS.match(command), self.a.last_unknown
        if this and missed and time.time() - self.a.unknown_at < 300:  # объясняет команду, которую я только что не понял
            steps = [s.strip() for s in NEXT.split(this.group(1)) if s.strip()]
            if len(steps) == 1 and command.startswith("это значит"):
                return False  # одна команда: запоминается как другое название
            if all(self.can(s) for s in steps):
                self.a.last_unknown = ""
                self.save(missed, steps)
                if missed in self.known:
                    self.run(missed, opener)
            else:
                say("Не все слова понял. Скажите, например: это значит открой хром, потом открой телеграм.")
            return True
        when = WHEN.match(command)
        if when:
            found = self.split(when.group(1))
            if found:
                self.save(*found)
            else:
                say("Не все слова понял. Скажите, например: когда я скажу работа, открой хром, потом открой телеграм.")
            return True
        means = MEANS.match(command)
        if means:
            steps = [s.strip() for s in NEXT.split(means.group(2)) if s.strip()]
            if all(self.can(s) for s in steps):
                self.save(means.group(1), steps)
            else:
                say("Слово услышал, но не понял, что при нём делать. Назовите команду, которую я знаю.")
            return True
        if LIST.match(command):
            for name, steps in self.known.items():
                print("  %s: %s" % (name, ", потом ".join(steps)))
            say("Я выучил: %s." % ", ".join(list(self.known)[:10]) if self.known else
                "Пока ничего. Скажите: научись, и название задачи.")
            return True
        show = SHOW.match(command)
        if show and difflib.get_close_matches(show.group(1), self.known, 1, 0.75):
            name = difflib.get_close_matches(show.group(1), self.known, 1, 0.75)[0]
            say("%s: %s." % (name, ", потом ".join(self.known[name])))
            return True
        forget = FORGET.match(command)
        if forget:
            near = difflib.get_close_matches(forget.group(1), self.known, 1, 0.8)
            if near:
                del self.known[near[0]]
                self.write()
                say("Забыл задачу " + near[0])
                return True
        if LEARN_WORD.match(command):
            name = (RECORD.match(command).group(1) or "") if RECORD.match(command) else ""
            name = re.sub(r"^(?:делать|мою|мне|что) ", "", name)
            if name in ("", "этому", "это", "этой", "эту") and self.a.last_unknown and time.time() - self.a.unknown_at < 120:
                name, self.a.last_unknown = self.a.last_unknown, ""  # «научись» сразу после непонятой команды
            self.name, self.steps, self.until = name, [], time.time() + 300
            say("Учу: %s. Говорите команды по одной. В конце скажите: готово." % name if name else "Как назвать эту задачу?")
            return True
        name = self.find(command)
        if name:
            print("Делаю задачу:", name)
            self.run(name, opener)
            return True
        return False
