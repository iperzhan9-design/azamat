# -*- coding: utf-8 -*-
"""Место на диске: показывает большое и давно не нужное, удаляет в корзину только названное и только после «да»."""
import os
import re
import shutil
import tempfile
import threading
import time

import extras
import items
import places

HERE = os.path.dirname(os.path.abspath(__file__))
SHOW = re.compile(r"^(?:(?:покажи|найди|посмотри|скажи|проверь|мне|все|какие|есть|что|у|меня|там) )*(?:ненужн\w+|лишн\w+ (?:файл\w*|папк\w*|вещ\w*)|больш\w+ файл\w*|"
                  r"тяжел\w+ файл\w*|мусор)(?: (?:вещ\w+|файл\w*|папк\w*|мне))*(?: (?:на|в) (рабоч\w+ стол\w*|загрузк\w+|документ\w+|видео|компьютере|диске))?$"
                  r"|^(?:что занимает место|освободи место|почисти (?:компьютер|диск|место)|очисти (?:компьютер|диск)|(?:хранилище|память|диск|место) "
                  r"(?:заполнил\w+|заполняется|заканчивается|закончил\w+|кончил\w+))(?: на (?:диске|компьютере))?$")
DELETE = re.compile(r"^(?:это )?(?:удали|удалить|удаляй|сотри|убери)(?: мне)? (.+)$")
OPEN = re.compile(r"^(?:покажи|открой)(?: мне)? (?:номер )?(.+)$")
BIN = re.compile(r"^(?:очисти|почисти|опустоши) корзину$")
TEMP = re.compile(r"^(?:очисти|почисти|удали) временные файлы$")
MORE = re.compile(r"^(?:покажи )?(?:еще|дальше|следующие)$")
SKIP = (".lnk", ".url", ".ini", ".tmp", ".part", ".crdownload")
MONTH = 30 * 86400


def size_text(size):
    if size >= 2 ** 30:
        return ("%.1f гигабайт" % (size / 2 ** 30)).replace(".", ",")
    return "%d мегабайт" % max(1, round(size / 2 ** 20))


def age_text(days):
    if days >= 365:
        years = days // 365
        return "больше года" if years == 1 else "больше %d лет" % years
    return "%d мес." % (days // 30) if days >= 30 else "меньше месяца"


def measure(path, until):
    """(размер, когда последний раз трогали)"""
    size, used = 0, 0
    if os.path.isfile(path):
        info = os.stat(path)
        return info.st_size, max(info.st_mtime, info.st_atime)
    for top, folders, files in os.walk(path):
        if time.time() > until:
            break
        for name in files:
            try:
                info = os.stat(os.path.join(top, name))
            except OSError:
                continue
            size += info.st_size
            used = max(used, info.st_mtime, info.st_atime)
    return size, used or os.stat(path).st_mtime


def own(path):
    """Самого помощника и папку, где он лежит, никогда не предлагаем."""
    path = os.path.normcase(os.path.realpath(path))
    home = os.path.normcase(os.path.realpath(HERE))
    return home == path or home.startswith(path + os.sep) or path.startswith(home + os.sep)


def roots(where=""):
    home = os.path.expanduser("~")
    named = {"рабоч": places.desktops(), "загруз": [os.path.join(home, "Downloads")], "докум": [os.path.join(home, "Documents")],
             "видео": [os.path.join(home, "Videos")]}
    for start, found in named.items():
        if where.startswith(start):
            return [p for p in found if os.path.isdir(p)]
    every = places.desktops() + [os.path.join(home, n) for n in ("Downloads", "Documents", "Videos", "Music", "Pictures")]
    return [p for p in dict.fromkeys(every) if os.path.isdir(p)]


def scan(tops, seconds=40, now=None):
    """[(путь, размер, дней без дела)]: сначала то, что занимает много и давно лежит."""
    now, until, found = now or time.time(), time.time() + seconds, []
    known = {os.path.normcase(os.path.realpath(t)) for t in tops}
    for top in tops:
        try:
            names = os.listdir(top)
        except OSError:
            continue
        for name in names:
            path = os.path.join(top, name)
            if time.time() > until:
                break
            if name.startswith((".", "~$")) or name.lower().endswith(SKIP) or own(path) or os.path.islink(path):
                continue
            if os.path.normcase(os.path.realpath(path)) in known:
                continue
            try:
                size, used = measure(path, until)
            except OSError:
                continue
            if size >= 2 ** 20:
                found.append((path, size, int(max(0, now - used) // 86400)))
    return sorted(found, key=lambda x: -x[1] * (1 + min(x[2], 720) / 60))


def numbers(text):
    """«первое и третье», «номер пять» -> [1, 3], [5]; пусто, если есть непонятные слова."""
    found, words = [], [w for w in text.split() if w not in ("и", "номер", "номера", "под", "файл", "папку", "еще", "строку")]
    i = 0
    while i < len(words):
        number = items.ordinal(words[i])
        if number:
            i += 1
        else:
            number, i = extras.number(words, i)
        if not number:
            return []
        found.append(number)
    return found


class Clean:
    def __init__(self, assistant):
        self.a, self.rows, self.at, self.page, self.worker = assistant, [], 0, 0, None

    def showing(self):
        return bool(self.rows) and time.time() - self.at < 300

    def chosen(self, text):
        picked = numbers(text)
        if picked:
            return [self.rows[n - 1] for n in picked if 0 < n <= len(self.rows)]
        names = {places.norm(os.path.splitext(os.path.basename(r[0]))[0]): r for r in self.rows}
        name = self.a.best(re.sub(r"^(?:файл|папку) ", "", text), names)
        return [names[name]] if name else []

    def mine(self, command):
        if SHOW.match(command) or BIN.match(command) or TEMP.match(command):
            return True
        if not self.showing():
            return False
        asked = DELETE.match(command) or OPEN.match(command)
        return bool(MORE.match(command) or asked and self.chosen(asked.group(1)))

    def tell(self):
        rows = self.rows[self.page:self.page + 10]
        for i, (path, size, days) in enumerate(rows, self.page + 1):
            print("  %d. %s: %s, без дела %s  (%s)" % (i, os.path.basename(path), size_text(size), age_text(days), os.path.dirname(path)))
        free = shutil.disk_usage(os.path.expanduser("~")).free
        short = ". ".join("%d: %s, %s" % (i, os.path.splitext(os.path.basename(p))[0][:40], size_text(s)) for i, (p, s, _) in enumerate(rows[:5], self.page + 1))
        self.at = time.time()
        self.a.follow_until = time.time() + 60
        self.a.actions.system.say("Свободно %s. Больше всего занимают: %s. Весь список на экране. Скажите, например: удали второе." % (size_text(free), short))

    def handle(self, command):
        say = self.a.actions.system.say
        show = SHOW.match(command)
        if show:
            if self.worker and self.worker.is_alive():
                say("Ещё считаю.")
                return True
            tops = roots(show.group(1) or "")

            def work():
                self.rows, self.page = scan(tops), 0
                if self.rows:
                    self.tell()
                else:
                    say("Больших ненужных файлов не вижу.")
            say("Смотрю, что занимает место.")
            self.worker = threading.Thread(target=work, daemon=True)
            self.worker.start()
            return True
        if BIN.match(command):
            self.a.ask("Очистить корзину? Вернуть файлы будет нельзя. Скажите да или нет.", self.empty_bin)
            return True
        if TEMP.match(command):
            self.a.ask("Удалить старые временные файлы программ? Скажите да или нет.", self.temp)
            return True
        if not self.showing():
            return False
        if MORE.match(command):
            if self.page + 10 < len(self.rows):
                self.page += 10
                self.tell()
            else:
                say("Это весь список.")
            return True
        delete = DELETE.match(command)
        if delete:
            chosen = self.chosen(delete.group(1))
            if not chosen:
                return False
            names = ", ".join(os.path.basename(r[0]) for r in chosen)
            print("В корзину:", names)
            self.a.ask("Удалить в корзину: %s, %s? Скажите да или нет." % (names, size_text(sum(r[1] for r in chosen))), lambda: self.delete(chosen))
            return True
        asked = OPEN.match(command)
        chosen = self.chosen(asked.group(1)) if asked else []
        if chosen:
            self.at = time.time()
            say("Открываю." if self.a.open_with([chosen[0][0]]) else "Не получилось открыть.")
            return True
        return False

    def delete(self, chosen):
        done = []
        for row in chosen:
            if not own(row[0]) and os.path.exists(row[0]) and self.a.actions.system.recycle(row[0]):
                done.append(row)
        self.rows = [r for r in self.rows if r not in done]  # номера сдвигаются, поэтому список печатаем заново
        self.page, self.at = 0, time.time()
        for i, (path, size, _) in enumerate(self.rows[:10], 1):
            print("  %d. %s: %s" % (i, os.path.basename(path), size_text(size)))
        say = self.a.actions.system.say
        if len(done) == len(chosen):
            say("Убрал в корзину. Место освободится, когда скажете: очисти корзину. Номера в списке обновились.")
        else:
            say("Удалил не всё: файл занят другой программой или защищён.")

    def empty_bin(self):
        self.a.actions.system.say("Корзина пуста." if self.a.actions.system.empty_bin() else "Корзина уже пустая или занята.")

    def temp(self, folder=None):
        folder, freed, old = folder or tempfile.gettempdir(), 0, time.time() - 3 * 86400
        for top, _, files in os.walk(folder):
            for name in files:
                path = os.path.join(top, name)
                try:
                    info = os.stat(path)
                    if max(info.st_mtime, info.st_ctime) < old and not own(path):
                        os.remove(path)
                        freed += info.st_size
                except OSError:
                    continue  # файл занят
        self.a.actions.system.say("Готово, освободил %s." % size_text(freed) if freed else "Старых временных файлов нет.")
