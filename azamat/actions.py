# -*- coding: utf-8 -*-
"""Команды помощника, кроме открытия программ. Всё работает без интернета."""
import difflib
import os
import re
import subprocess
import threading
import time
import urllib.parse

import channel
import extras
import health
import tasks
import tune
import voice
import windows

HERE = os.path.dirname(os.path.abspath(__file__))
MONTHS = ("января февраля марта апреля мая июня июля августа сентября октября ноября декабря").split()
NUMBERS = {"один": 1, "одну": 1, "одна": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
           "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
           "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
           "восемнадцать": 18, "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40,
           "пятьдесят": 50, "шестьдесят": 60}
HELP = ("Я открываю и закрываю программы, управляю звуком, говорю время и дату, запоминаю дела, ставлю таймер "
        "и напоминания, ищу в интернете. Примеры написаны на экране.")
HELP_SCREEN = """
  открой телеграм / закрой хром / закрой все программы
  громче / тише / выключи звук / пауза / следующая песня
  какой сегодня день / который час / какое число
  запомни позвонить клиенту / что надо сделать / сделал первое
  таймер на пять минут / напомни через десять минут позвонить
  найди в интернете рецепт плова / найди на ютубе психология
  как компьютер / сколько места на диске / сделай скриншот
  когда я скажу танки открой калькулятор   (выучит новую команду)
  покажи ненужные файлы, потом: удали второе (в корзину, переспросит) / очисти корзину / настрой себя
  установи программу капкат / говори быстрее / поменяй голос на женский / включайся вместе с компьютером
  научись <название>, потом команды по одной, в конце: готово      (выучит целую задачу)
  когда я скажу работа открой хром потом открой телеграм / чему ты научился / забудь задачу работа
  начни диктовку ... конец диктовки / открой диктовку
  какая погода / новости / переведи на английский добрый день / план на день / разбуди меня в семь
  прочитай новые сообщения / позвони Айгерим / открой тему <название> (в группе с темами)
  открой папку <любое название> / покажи папки / открой папку номер три
  зайди в телеграм в группу новости и напиши привет / отправь
  найди в телеграме Айгерим / открой первый
  нажми на настройки / покажи сетку, потом: нажми двенадцать / листай вниз
  скопируйте ссылку на канал и скажите: запомни ссылку как мой канал / потом: открой мой канал
  запомни этот чат как работа / запомни эту папку как ролики / запомни эту песню как любимая / что ты запомнил
  открой в телеграме четвертую строку / выйди из телеграма / стоп (прекратит поиск)
  открой папку музыка / поставь пятую музыку / открой третий файл / закрой папку
  поставь музыку (с ютуба) / закрой ютуб / закрой лишние программы
  исправь свои ошибки   (сам скачает исправленную версию)
  это значит открой ютуб   (сказать сразу после «не понял»)
  выключи компьютер / выключись
"""
WEEKDAYS = "понедельник вторник среда четверг пятница суббота воскресенье".split()
TALK = {
    "привет": "Здравствуйте! Слушаю вас.",
    "как дела": "Всё хорошо, я работаю. Что сделать?",
    "спасибо": "Пожалуйста.",
    "как тебя зовут": "Меня зовут Азамат. Я ваш помощник на этом компьютере.",
    "ты меня слышишь": "Да, я вас слышу.",
    "работаешь без интернета": "Да. Без интернета я открываю и закрываю программы и папки, включаю музыку с компьютера, "
                               "говорю время и помню дела. Интернет нужен для ютуба, поиска и обновлений.",
}
KEYS = {  # фраза: (клавиши Windows, сколько раз)
    "громче": ([0xAF], 5), "сделай громче": ([0xAF], 5),
    "тише": ([0xAE], 5), "сделай тише": ([0xAE], 5),
    "выключи звук": ([0xAD], 1), "включи звук": ([0xAD], 1),
    "пауза": ([0xB3], 1), "продолжи": ([0xB3], 1), 
    "следующая песня": ([0xB0], 1), "предыдущая песня": ([0xB1], 1),
    "сверни все окна": ([0x5B, 0x44], 1), "сверни все": ([0x5B, 0x44], 1),
    "на весь экран": ([0x46], 1), "перемотай вперед": ([0x4C], 1), "перемотай назад": ([0x4A], 1),
    "сделай снимок экрана": ([0x5B, 0x2C], 1), "сделай скриншот": ([0x5B, 0x2C], 1),
}


PLAYERS = {"wmplayer.exe", "music.ui.exe", "video.ui.exe", "vlc.exe", "aimp.exe", "winamp.exe", "mpc-hc.exe", "mpc-hc64.exe",
           "mpc-be.exe", "mpc-be64.exe", "potplayermini.exe", "potplayermini64.exe", "kmplayer.exe", "kmplayer64.exe",
           "foobar2000.exe", "microsoft.media.player.exe", "itunes.exe", "gom.exe"}
PLAYER_TITLES = ("groove", "музыка", "кино и тв", "movies", "медиаплеер", "проигрыватель", "media player")


class System:
    """Всё, что реально трогает Windows."""

    def press(self, keys):
        import ctypes
        for k in keys:
            ctypes.windll.user32.keybd_event(k, 0, 1 if 0x21 <= k <= 0x28 else 0, 0)  # 1: стрелки, а не цифры справа
        for k in reversed(keys):
            ctypes.windll.user32.keybd_event(k, 0, 3 if 0x21 <= k <= 0x28 else 2, 0)

    def windows(self):
        return windows.visible()

    def active(self):
        return windows.active()

    def close(self, hwnd):
        windows.close(hwnd)

    def close_tab(self, hwnd, fits):
        return windows.close_tab(hwnd, fits)

    def front(self, hwnd):
        return windows.front(hwnd)

    def type_text(self, text):
        windows.type_text(text)

    def click(self, x, y, pixels=False):
        windows.click(x, y, pixels)

    def clipboard(self):
        return windows.clipboard()

    def recycle(self, path):
        return windows.recycle(path)

    def empty_bin(self):
        return windows.empty_bin()

    def winget(self, args):
        return tune.winget(args)

    def autostart(self, on):
        try:
            return subprocess.call(["powershell", "-NoProfile", "-Command", tune.SHORTCUT], timeout=60, creationflags=tune.HIDE,
                                   env=dict(os.environ, AZAMAT_ON="1" if on else "0", AZAMAT_HOME=tune.HERE)) == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def buttons(self):
        return windows.buttons()

    def grid(self, columns, rows):
        return windows.grid(columns, rows)

    def first_video(self, query):
        return channel.first_video(query)

    def open(self, target):
        try:
            os.startfile(target)
        except OSError:
            self.say("Не получилось открыть.")

    def online(self):
        return channel.online()

    def lock(self):
        import ctypes
        ctypes.windll.user32.LockWorkStation()

    def run(self, args):
        return subprocess.call(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def say_wait(self, text):
        """Сказать и дождаться конца речи."""
        process = self.say(text)
        if process:
            process.wait()

    def say(self, text):
        print(text)
        return voice.Speech(text)


def similar(a, b, cutoff=0.86):
    return difflib.SequenceMatcher(None, a, b).ratio() >= cutoff


def seconds_from(words):
    number = sum(NUMBERS.get(w, int(w) if w.isdigit() else 0) for w in words) or 1
    for w in words:
        if w.startswith("секунд"):
            return number
        if w.startswith("минут"):
            return number * 60
        if w.startswith("час"):
            return number * 3600
    return 0


def norm_title(text):
    return " ".join("".join(c if c.isalnum() else " " for c in text.lower().replace("ё", "е")).split())


BROWSERS = {"chrome.exe", "msedge.exe", "browser.exe", "opera.exe", "firefox.exe", "brave.exe"}
SITES = {"ютуб": "youtube", "студию": "youtube studio", "инстаграм": "instagram", "тик ток": "tiktok",
         "ватсап": "whatsapp", "почту": "gmail", "вконтакте": "вконтакте", "чат джипити": "chatgpt", "клауд": "claude"}
MUSIC = re.compile(r"^(?:открой|поставь|найди|сыграй|поищи) (?:мне )?(?:любую |какую нибудь |хорошую )?"
                   r"(музык\w*|песн\w*|трек\w*|клип\w*)(?: (.+))?$")
ON_YOUTUBE = re.compile(r"(?:^| )(?:на|в|по) ю ?т[ую]б\w*(?= |$)")


def tab_title(title):
    """Заголовок вкладки без названия самого браузера."""
    return re.sub(r"\s[-\u2013\u2014]\s(?:google chrome|chrome|яндекс.*|microsoft\W*edge|opera|mozilla firefox|brave)\s*$", "",
                  title.lower())


class Actions:
    def __init__(self, system, close_map, channels=None):
        self.channels = channels or {}
        self.more_channels = lambda: {}
        self.system = system
        self.close_map = close_map
        self.pending = None  # (что подтвердить, до какого времени)
        self.local_song = ""  # какой файл с компьютера сейчас играет
        self.problem = ""  # почему не вышла прошлая команда

    def close(self, words):
        say = self.system.say
        was_folder = "папку" in words
        words = [w for w in words if w not in ("программу", "приложение", "игру", "мне", "пожалуйста", "папку", "вкладку",
                                               "сайт", "файл", "в", "на")]
        target = " ".join(words)
        if not target and was_folder:
            folders = [w[0] for w in self.system.windows() if w[2].lower() == "explorer.exe"]
            if folders:
                self.system.close(folders[0])  # первая в списке та, что сверху
            say("Закрываю папку." if folders else "Открытых папок не вижу.")
            return
        if words[:2] == ["все", "кроме"]:
            self.close_except(words[2:])
            return
        if target in ("", "это", "эту", "окно", "это окно"):
            hwnd = self.system.active()
            if hwnd:
                self.system.close(hwnd)
            else:
                say("Не вижу, какое окно закрыть.")
            return
        if target in ("все", "все программы", "все окна"):
            self.pending = ("close all", time.time() + 15)
            say("Точно закрыть все? Скажите: да.")
            return
        site = difflib.get_close_matches(target, list(SITES), n=1, cutoff=0.75)
        for word in words:
            site = site or (difflib.get_close_matches(word, list(SITES), n=1, cutoff=0.85) if len(word) > 3 else [])
        if site:
            def fits(title):
                return SITES[site[0]] in tab_title(title)
            open_now = self.system.windows()
            browsers = [w for w in open_now if w[2].lower() in BROWSERS]
            for hwnd, title, _ in sorted(browsers, key=lambda w: not fits(w[1])):
                if self.system.close_tab(hwnd, fits):
                    say("Закрываю.")
                    return
            for hwnd, title, _ in browsers:  # вкладку не удалось, но она сейчас открыта: закрываем окно
                if fits(title):
                    self.system.close(hwnd)
                    say("Закрываю окно.")
                    return
        if not site and any(difflib.get_close_matches(w, ("браузер", "интернет", "гугл", "хром", "хрома", "храм", "кром"), 1, 0.75)
                            for w in words):
            found = [w[0] for w in self.system.windows() if w[2].lower() in BROWSERS]
            for hwnd in found:
                self.system.close(hwnd)
            say("Закрываю." if found else "Браузер не открыт.")
            return
        key = difflib.get_close_matches(target, list(self.close_map), n=1, cutoff=0.8)
        exe = self.close_map[key[0]].lower() if key else None
        found = []
        for hwnd, title, name in self.system.windows():
            if exe:
                if name.lower() == exe:
                    found.append(hwnd)
            elif self.score(target, norm_title(os.path.splitext(name)[0])) >= 0.75 \
                    or self.score(target, norm_title(title)) >= 0.75:
                found.append(hwnd)
        for hwnd in found:
            self.system.close(hwnd)
        if not found and len(words) > 1:  # в конец могли попасть лишние слова, например из песни
            self.close(words[:-1])
            return
        if not found:
            self.problem = "Среди открытых окон нет похожего названия. Скажите: закрой окно, и я закрою то, что сверху."
        say("Закрываю." if found else "Не нашёл открытую программу " + target)

    def stop_music(self):
        """Закрывает проигрыватель, а если музыка играет в браузере, ставит её на паузу."""
        stem = os.path.splitext(self.local_song)[0].lower()
        for hwnd, title, exe in self.system.windows():
            name = title.lower()
            if (exe.lower() in PLAYERS or stem and stem in name and exe.lower() != "explorer.exe"
                    or exe.lower() == "applicationframehost.exe" and any(t in name for t in PLAYER_TITLES)):
                self.system.close(hwnd)
                self.local_song = ""
                self.system.say("Выключил музыку.")
                return
        self.local_song = ""
        self.system.press([0xB3])

    def close_except(self, keep):
        """«Закрой лишние программы, кроме ...»: сначала называет, что закроет, и переспрашивает."""
        say = self.system.say
        keep = [w for w in keep if w not in ("программы", "программу", "и", "меня", "вкладки", "окна")]
        saved = SITES.get(" ".join(keep), "")
        hwnds, names = [], []
        for hwnd, title, exe in self.system.windows():
            name = os.path.splitext(exe)[0]
            own = "claude" in (title + exe).lower()
            asked = any(self.score(w, norm_title(part)) >= 0.75 for w in keep for part in (title, name) if len(w) > 2)
            if own or asked or (saved and saved in title.lower()):
                continue
            hwnds.append(hwnd)
            names.append("папку" if exe.lower() == "explorer.exe" else name)
        if not hwnds:
            say("Лишних программ не вижу.")
            return
        self.pending = (tuple(hwnds), time.time() + 25)
        say("Закрою: " + ", ".join(sorted(set(names))) + ". Точно? Скажите: да.")

    def music(self, command):
        """«поставь музыку», «поставь песню ...», «на ютубе найди ... и поставь»: включает первый ролик."""
        text = " ".join(command.split())
        on_youtube = ON_YOUTUBE.search(text)
        text = " ".join(ON_YOUTUBE.sub(" ", text).split())
        text = re.sub(r"^(?:поищи|поискай|ищи|найти|включи|сыграй|запусти) ", "найди ", text)
        if "папк" in text or "без интер" in text:
            return False
        play = " и поставь" in text or " и включи" in text or text.startswith("поставь")
        text = re.sub(r" и (?:поставь|включи|открой).*$", "", text)
        text = re.sub(r" (?:любую|любое|какую нибудь)$", "", text)
        found = MUSIC.match(text)
        if found:
            query = (found.group(1) + " " + found.group(2)) if found.group(2) else "популярная музыка"
        elif on_youtube and re.match(r"^(?:найди|поставь|открой) \S", text):
            query = text.split(" ", 1)[1]
        else:
            return False
        if not self.system.online():
            self.system.say("Нет интернета. Включите его и повторите.")
            return True
        link = self.system.first_video(query) if found or play else None
        self.system.open(link or "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query))
        self.system.say("Включаю." if link else "Открываю поиск на ютубе.")
        return True

    def music_like(self, command):
        return "папк" not in command and "без интер" not in command and bool(MUSIC.match(command) or ON_YOUTUBE.search(command))

    def search(self, question):
        self.system.open("https://www.google.com/search?q=" + urllib.parse.quote(question))
        self.system.say("Открываю ответ в браузере.")

    def handle(self, command):
        """True, если команда выполнена здесь."""
        say = self.system.say
        words = command.split()
        if self.pending:
            args, until = self.pending
            self.pending = None
            if time.time() < until and command in ("да", "подтверждаю"):
                if isinstance(args, tuple):
                    for hwnd in args:
                        self.system.close(hwnd)
                    say("Закрываю.")
                elif args == "close all":
                    for window in self.system.windows():
                        self.system.close(window[0])
                    say("Закрываю всё.")
                else:
                    self.system.run(args)
                    say("Через тридцать секунд. Чтобы отменить, скажите: отмени выключение.")
                return True
            if command in ("нет", "отмена"):
                say("Отменил.")
                return True
        if command in ("выключи компьютер", "перезагрузи компьютер"):
            flag = "/r" if command.startswith("перезагрузи") else "/s"
            self.pending = (["shutdown", flag, "/t", "30"], time.time() + 15)
            say("Точно? Скажите: да.")
            return True
        if command in ("отмени выключение", "отмени перезагрузку"):
            self.system.run(["shutdown", "/a"])
            say("Отменил.")
            return True
        if command == "выключи музыку":
            self.stop_music()
            return True
        if words[0] in ("закрой", "закрыть"):
            self.close(words[1:])
            return True
        if self.music(command):
            return True
        if channel.handle(command, {**{k: v for k, v in self.channels.items() if v.strip()}, **self.more_channels()} or self.channels, say, self.system.open):
            return True
        if extras.youtube(command, say, self.system.open) or extras.handle(command, say):
            return True
        if words[0] == "найди" and len(words) > 1:
            rest = words[1:]
            for start in (["в", "интернете"], ["в", "гугле"], ["интернете"], ["мне"]):
                if rest[:len(start)] == start:
                    rest = rest[len(start):]
            if rest:
                self.search(" ".join(rest))
                return True
        if health.handle(command, say):
            return True
        if tasks.handle(command, say):
            return True
        if words[0] == "запиши" and len(words) > 1:
            with open(os.path.join(HERE, "notes.txt"), "a", encoding="utf-8") as f:
                f.write("%s  %s\n" % (time.strftime("%d.%m.%Y %H:%M"), " ".join(words[1:])))
            say("Записал.")
            return True
        if "таймер" in words:
            seconds = seconds_from(words)
            if seconds:
                timer = threading.Timer(seconds, say, ["Время вышло!"])
                timer.daemon = True
                timer.start()
                say("Таймер поставил.")
            else:
                say("Скажите, например: таймер на пять минут.")
            return True
        if similar(command, "который час", 0.8) or command in ("сколько времени", "сколько время"):
            say(time.strftime("Сейчас %H:%M"))
            return True
        if command in ("какое число", "какое сегодня число", "какая дата"):
            now = time.localtime()
            say("Сегодня %d %s" % (now.tm_mday, MONTHS[now.tm_mon - 1]))
            return True
        if command == "какой сегодня день":
            now = time.localtime()
            say("Сегодня %s, %d %s" % (WEEKDAYS[now.tm_wday], now.tm_mday, MONTHS[now.tm_mon - 1]))
            return True
        if command in TALK:
            say(TALK[command])
            return True
        if command in ("что ты умеешь", "помощь"):
            print(HELP_SCREEN)
            say(HELP)
            return True
        if command in ("заблокируй компьютер", "заблокируй экран"):
            self.system.lock()
            return True
        for phrase, (keys, times) in KEYS.items():
            if similar(command, phrase, 0.9):
                for _ in range(times):
                    self.system.press(keys)
                return True
        return False
