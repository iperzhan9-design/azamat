# -*- coding: utf-8 -*-
"""Азамат: офлайн голосовой помощник. Выполняет команды по голосу."""
import difflib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import channel
import clean
import dictate
import extras
from brain import Brain
import health
import hear
import learn
import inside
import items
import places
import saved
import skills
import tasks
import tune
import understand
import updater
import voice
import world
from actions import Actions, System

HERE = os.path.dirname(os.path.abspath(__file__))
VERBS = ("открой", "открыть", "зайди", "зайти", "запусти", "запустить", "включи", "включить")
FILLERS = ("в", "во", "на", "мне", "игру", "игра", "программу", "приложение", "пожалуйста", "так", "а", "ну")
NUMBERED = re.compile(r"\bпапку (?:под )?номер (.+)$|\bномер (.+)$")
BROWSER_WORDS = set("гугл гугле гугла хром хроме браузер браузере интернет интернете сайт новую вкладку через".split())
BRAIN = re.compile(r"^(?:установи|скачай|поставь|включи) (?:себе )?(?:разговор|чат|мозг|модель)(?: (?:без интернета|для разговора|себе))?$")
AGAIN = re.compile(r"^(?:поставь|включи|открой|запусти)(?: на)? (?:его|ее|него|нее|это|эту)$")
MEANT = re.compile(r"^(?:это значит|это означает|я имел в виду|имел в виду) (?:что )?(?:ты должен |надо |нужно )?(.+)$")
FOLDER = re.compile(r"^открой (?:мне )?(?:мою )?папку (.+)$")
QUESTIONS = ("кто", "что", "где", "когда", "почему", "зачем", "как", "какой", "какая", "какое", "какие", "сколько",
             "расскажи", "объясни", "скажи", "посоветуй")
FREE = ("запомни", "запиши", "напомни", "найди", "таймер", "поставь", "теперь", "забудь", "сделал", "проверь", "закрой")
SKIP = ("uninstall", "удалить", "удаление", "деинстал", "readme", "help", "справка")
TRANSLIT = dict(zip("абвгдежзийклмнопрстуфхцчшщъыьэюя",
                    ["a", "b", "v", "g", "d", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p",
                     "r", "s", "t", "u", "f", "h", "ts", "ch", "sh", "sch", "", "y", "", "e", "yu", "ya"]))


DEFAULT_CONFIG = {'name': 'азамат', 'owner': '', 'channels': {'первый': '', 'второй': '', 'третий': '', 'четвертый': ''}, 'aliases': {'телеграм': ['Telegram', 'tg:'], 'телегу': ['Telegram', 'tg:'], 'хром': ['Google Chrome'], 'браузер': ['Google Chrome', 'Microsoft Edge'], 'калькулятор': ['calc.exe'], 'блокнот': ['notepad.exe'], 'проводник': ['explorer.exe'], 'ворд': ['Word'], 'эксель': ['Excel'], 'стим': ['Steam'], 'контру': ['Counter-Strike 2', 'Counter-Strike'], 'майнкрафт': ['Minecraft Launcher', 'Minecraft'], 'загрузки': ['%USERPROFILE%\\Downloads'], 'документы': ['%USERPROFILE%\\Documents'], 'картинки': ['%USERPROFILE%\\Pictures'], 'заметки': ['%AZAMAT_HOME%\\notes.txt'], 'настройки': ['ms-settings:'], 'диспетчер задач': ['taskmgr.exe'], 'панель управления': ['control.exe'], 'пейнт': ['mspaint.exe'], 'корзину': ['shell:RecycleBinFolder'], 'ютуб': ['https://www.youtube.com'], 'студию': ['https://studio.youtube.com'], 'идеи': ['%AZAMAT_HOME%\\ideas.txt']}, 'close': {'хром': 'chrome.exe', 'браузер': 'chrome.exe', 'телеграм': 'Telegram.exe', 'телегу': 'Telegram.exe', 'блокнот': 'notepad.exe', 'ворд': 'WINWORD.EXE', 'эксель': 'EXCEL.EXE', 'стим': 'steam.exe'}}


def norm(text):
    return " ".join(text.lower().replace("ё", "е").split())


def translit(text):
    return "".join(TRANSLIT.get(c, c) for c in norm(text))


def load_config():
    os.environ["AZAMAT_HOME"] = HERE
    path = os.path.join(HERE, "commands.json")
    if not os.path.exists(path):  # файл настроек потерялся: создаём заново
        with open(path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
    try:
        with open(path, encoding="utf-8-sig") as f:
            config = json.load(f)
    except ValueError:  # файл настроек испорчен: откладываем его и берём обычные настройки
        os.replace(path, path + ".bad")
        return load_config()
    for part, extra in (("aliases", DEFAULT_CONFIG["aliases"]), ("aliases", MORE_ALIASES), ("close", DEFAULT_CONFIG["close"])):
        for key, value in extra.items():
            config.setdefault(part, {}).setdefault(key, value)
    return config


MORE_ALIASES = {
    "ватсап": ["WhatsApp", "https://web.whatsapp.com"], "инстаграм": ["Instagram", "https://www.instagram.com"],
    "тик ток": ["TikTok", "https://www.tiktok.com"], "гугл": ["https://www.google.com"],
    "интернет": ["Google Chrome", "Microsoft Edge", "https://www.google.com"], "почту": ["https://mail.google.com"],
    "дискорд": ["Discord"], "чат джипити": ["ChatGPT", "https://chatgpt.com"], "клауд": ["Claude", "https://claude.ai"],
    "яндекс": ["Yandex", "https://ya.ru"], "мой компьютер": ["explorer.exe"], "камеру": ["microsoft.windows.camera:"],
}


def store_apps():
    """Все программы из меню «Пуск», включая те, что из магазина Windows и без ярлыка."""
    script = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
              "Get-StartApps | ForEach-Object { $_.Name + [char]9 + $_.AppID }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", script], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=60,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    return parse_apps(out.decode("utf-8", "replace"))


def parse_apps(text):
    found = {}
    for line in text.lstrip("\ufeff").splitlines():
        name, tab, ident = line.partition("\t")
        if tab and ident.strip() and not any(s in name.lower() for s in SKIP):
            found.setdefault(norm(name), "shell:AppsFolder\\" + ident.strip())
    return found


def shortcut_dirs():
    env = os.environ
    menu = os.path.join("Microsoft", "Windows", "Start Menu", "Programs")
    dirs = [os.path.join(env[v], menu) for v in ("APPDATA", "PROGRAMDATA") if env.get(v)]
    for var in ("USERPROFILE", "PUBLIC", "OneDrive"):
        if env.get(var):
            dirs += [os.path.join(env[var], "Desktop"), os.path.join(env[var], "Рабочий стол")]
    return dirs


def find_programs(dirs):
    found = {}
    for top in dirs:
        for root, _, files in os.walk(top):
            for name in files:
                base, ext = os.path.splitext(name)
                if ext.lower() in (".lnk", ".url", ".appref-ms") and not any(s in base.lower() for s in SKIP):
                    found.setdefault(norm(base), os.path.join(root, name))
    return found


def score(spoken, name):
    """Насколько сказанное похоже на название программы (0..1)."""
    best = 0.0
    for a in (spoken, translit(spoken)):
        a = a.replace(" ", "")
        full = name.replace(" ", "")
        best = max(best, difflib.SequenceMatcher(None, a, full).ratio())
        for word in name.split():
            if len(word) >= 3:
                best = max(best, 0.95 * difflib.SequenceMatcher(None, a, word).ratio())
    return best


def best_program(spoken, programs, cutoff=0.72):
    ranked = sorted(((score(spoken, n), n) for n in programs), key=lambda x: (-x[0], len(x[1])))
    return ranked[0][1] if ranked and ranked[0][0] >= cutoff else None


def resolve(target, programs, aliases):
    """Возвращает список того, что пробовать открыть, по порядку."""
    key = difflib.get_close_matches(target, list(aliases), n=1, cutoff=0.8)
    if key:
        result = []
        for item in aliases[key[0]]:
            item = os.path.expandvars(item)
            if os.path.exists(item) or item.endswith(":") or item.startswith(("shell:", "https://")) or item.lower().endswith(".exe"):
                result.append(item)
            else:
                name = best_program(norm(item), programs, 0.8)
                if name:
                    result.append(programs[name])
        if result:
            return result
    name = best_program(target, programs)
    if name:
        return [programs[name]]
    words = target.split()  # «гугле ютуб»: ищем знакомое название внутри фразы, последнее важнее
    for size in range(len(words) - 1, 0, -1):
        for i in range(len(words) - size, -1, -1):
            part = " ".join(words[i:i + size])
            rest = words[:i] + words[i + size:]
            if any(w not in BROWSER_WORDS for w in rest):
                continue  # «музыка без интернета» это не «интернет»
            if len(part) > 3 and difflib.get_close_matches(part, list(aliases), n=1, cutoff=0.85):
                return resolve(part, programs, aliases)
    return []


def split_wake(text, wake):
    """(услышал ли имя, что сказано после имени)"""
    words = norm(text).split()
    if len(words) > 1 and difflib.SequenceMatcher(None, words[-1], wake).ratio() >= 0.8:
        before = words[:-1]  # имя сказано в конце: «открой ютуб азамат», «закрой папку азамат»
        if difflib.SequenceMatcher(None, before[0], wake).ratio() >= 0.8:
            before = before[1:]
        if before and before[-1] == "папку":
            before.append(words[-1])
        if before:
            return True, " ".join(before)
    for i, word in enumerate(words):
        if difflib.SequenceMatcher(None, word, wake).ratio() >= 0.8:
            return True, " ".join(words[i + 1:])
        if i + 1 < len(words) and difflib.SequenceMatcher(None, word + words[i + 1], wake).ratio() >= 0.9:
            return True, " ".join(words[i + 2:])  # имя расслышано как два слова
    return False, " ".join(words)


def parse(command):
    """(есть ли глагол 'открой', название цели)"""
    words = command.split()
    verb = any(w in VERBS for w in words)
    return verb, " ".join(w for w in words if w not in VERBS and w not in FILLERS)


def beep(ok=True):
    try:
        import winsound
        winsound.Beep(900 if ok else 300, 150)
    except Exception:
        pass


def open_first(targets):
    for item in targets:
        try:
            os.startfile(item)
            return True
        except OSError:
            continue
    return False


def number_in(command):
    return bool(items.parse(command))


class Assistant:
    def __init__(self, config, programs, system=None):
        self.wake = norm(config.get("name", "азамат"))
        self.aliases = {norm(k): v for k, v in config.get("aliases", {}).items()}
        self.programs = programs
        self.waiting_until = 0
        self.flush = False
        self.restart = False
        self.last_unknown = ""
        self.last_folder = ""
        self.shown_at = 0  # когда открыли папку
        self.last_number = 0  # какую по счёту песню включили
        self.listed = []  # папки, показанные списком с номерами
        self.last_said = ""
        self.follow_until = 0
        self.playing = False  # мы включили музыку или видео
        self.hushed = False  # звук временно заглушён, чтобы расслышать команду
        self.phrases = config.get("phrases", {})
        self.folders, self.files = {}, {}
        self.config_owner, self.installing = config.get("owner", ""), None
        self.brain = Brain(config.get("owner", ""))
        self.actions = Actions(system or System(), config.get("close", {}), config.get("channels", {}))
        self.actions.score = score
        self.inside = inside.Inside(self)
        self.last_item = ""
        self.saved = saved.Saved(self, config)
        self.question = None  # (что сделать, если «да»; что сделать, если «нет»; что услышали; до какого времени)
        self.disk_search = 0  # номер поиска по диску, 0: не ищем
        self.check_now = threading.Event()  # проверить обновления сразу
        self.newer = 0  # номер вышедшей новой версии
        self.woke_at = time.time()  # когда к нам обращались
        self.ear = hear.Ear()
        self.open_with = open_first
        self.skills = skills.Skills(self, config)
        self.dictation = dictate.Dictation(self)
        self.world = world.World(self, config)
        self.clean = clean.Clean(self)
        self.tune = tune.Tune(self, config)
        self.unknown_at = 0
        self.actions.more_channels = self.saved_channels

    @staticmethod
    def best(name, known):
        return best_program(name, known, 0.75)

    def saved_channels(self):
        """Ютуб-каналы, которые запомнили голосом: «запомни ссылку как второй канал»."""
        return {name: item["to"] for name, item in self.saved.items.items() if item["kind"] == "link" and re.search(r"youtube\.com/(?:@|channel/|c/|user/)", item["to"])}

    def does_more(self, command):
        """Команды из новых разделов: погода, новости, перевод, диктовка, будильник, план."""
        return bool(self.world.mine(command) or self.clean.mine(command) or self.tune.mine(command) or dictate.START.match(command) or re.match(r"^(?:открой|покажи) (?:мою |последнюю )?диктовку$", command)
                    or extras.ALARM.match(command) or tasks.PLAN.match(command) or BRAIN.match(command))

    def talk(self, action):
        """Разговор: говорим до конца, потом выбрасываем услышанное, чтобы не отвечать самому себе."""
        def say(text):
            self.flush = True
            self.actions.system.say_wait(text)
        return action(say)

    def handle(self, text, opener=open_first):
        self.open_with = opener
        if self.dictation.on:
            self.dictation.add(text)
            return True
        woke, command = split_wake(text, self.wake)
        if inside.STOP.match(command) and self.working():
            self.stop_work()
            return True
        if woke:
            self.woke_at = time.time()
        if self.brain.chatting and not woke:
            self.talk(lambda say: self.brain.handle(command, say) or self.brain.reply(command, say))
            return True
        if command and self.skills.recording() and not self.skills.inside():
            if not (self.question and understand.canon(command)[0] in ("да", "нет")) and self.skills.record(command, woke, opener):
                return True
            woke = True  # во время обучения имя повторять не нужно
        if not woke and time.time() < self.follow_until:
            # имя расслышали неверно («а дома, открой пятую»): берём с самой команды
            words = command.split()
            start = [i for i, w in enumerate(words[:4]) if items.VERB.match(w)]
            if start and start[0] and not re.search(r"\bкла?[уо]у?д", command) and self.sure(" ".join(words[start[0]:])) and not self.sure(command):
                command = " ".join(words[start[0]:])
        if not woke and time.time() > self.waiting_until:
            # сразу после команды можно продолжить без имени, но только понятной командой
            if time.time() > self.follow_until or "клауд" in command or not self.sure(command):
                return True
        self.follow_until = 0
        if not command:
            if woke:
                self.waiting_until = time.time() + 15
                print("Слушаю...")
                beep()
            return True
        self.waiting_until = 0
        if self.skills.running() and not self.skills.inside() and understand.canon(command)[0] not in ("да", "нет"):
            self.skills.stop()
        if self.inside.busy():
            self.inside.stop()  # новая команда важнее прежнего поиска
        question, self.question = self.question, None
        if question and time.time() < question[3]:
            answer = understand.canon(command)[0]
            if answer == "да" and callable(question[0]):
                question[0]()
                return True
            if answer == "да":
                if question[2] and question[0] != question[2]:
                    self.teach(question[2], question[0])  # в следующий раз не переспросит
                return self.handle(self.wake + " " + question[0], opener)
            if answer == "нет":
                if question[1]:
                    question[1]()
                else:
                    self.follow_until = time.time() + 20
                    self.actions.system.say("Хорошо. Повторите, что сделать.")
                return True
        if re.match(r"^(?:прекрати|остановись|перестань|хватит)$", command) and not self.playing and not self.brain.chatting:
            self.actions.system.say("Я сейчас ничего не делаю.")
            return True
        if self.skills.handle(command, opener):
            return True
        parts = command.split(" и ")
        if len(parts) > 1 and all(understand.canon(p)[0].split()[0] in ("открой", "закрой") and understand.canon(p)[1] for p in parts):
            for part in parts:
                self.handle(self.wake + " " + part, opener)
            return True
        said = command
        meant = MEANT.match(command)
        if meant:
            if not self.sure(meant.group(1)):
                self.actions.system.say("Эту команду я тоже не знаю. Скажите: что ты умеешь.")
                return True
            if self.last_unknown and understand.canon(meant.group(1))[0] != "исправь свои ошибки":
                self.teach(self.last_unknown, meant.group(1))
            return self.handle(self.wake + " " + meant.group(1), opener)
        again = self.phrases.get(command)
        if again and not self.sure(again):
            del self.phrases[command]  # раньше запомнил непонятное значение, забываем
        said = self.phrases.get(command, command)
        command, _ = understand.canon(said)
        self.note_playing(command)
        if command == "исправь свои ошибки":
            return self.fix()
        if command == "почему не вышло":
            self.actions.system.say(self.actions.problem or (
                "Наверное, я неправильно расслышал. Я услышал: " + self.last_said if self.last_said else "Скажите, что сделать."))
            return True
        self.last_said, self.actions.problem = said, ""
        if BRAIN.match(said):
            return self.install_brain()
        if self.dictation.handle(said, opener) or self.world.handle(said) or self.clean.handle(said) or self.tune.handle(said) or self.day_plan(said):
            return True
        if self.saved.handle(said, opener) or self.inside.handle(said) or self.named_song(said, opener):
            return True
        if self.last_item and AGAIN.match(said):
            self.actions.system.say("Включаю." if opener([self.last_item]) else "Не получилось открыть.")
            return True
        if command == "покажи папки":
            return self.list_folders()
        numbered = NUMBERED.search(said)
        if numbered and self.listed:
            number = places.digits(numbered.group(1) or numbered.group(2)).split()[0]
            index = int(number) if number.isdigit() else items.ordinal(number)
            if 0 < index <= len(self.listed):
                return self.show_folder(self.listed[index - 1], "", opener)
        path = self.said_folder(said, command)
        if path:
            return self.show_folder(path, said, opener)
        if self.track(said, opener):
            return True
        if command == "ты открыл папку":
            self.follow_until = time.time() + 15
            self.actions.system.say("Да, открыл папку %s. Скажите номер, что в ней открыть." % os.path.basename(self.last_folder.rstrip("\\/"))
                                    if self.last_folder else "Нет, папку я пока не открывал.")
            return True
        if command == "какая у тебя версия":
            self.actions.system.say("У меня версия " + VERSION)
            return True
        if command == "что в папке":
            return self.tell_folder()
        if re.search(r"\bпапк[уае]\b", said) and not re.search(r"\b(?:закр|убери|удали|созда)", said):
            name = self.folder_name(said)
            if name:
                return self.open_folder(name, opener)
        folder = FOLDER.match(command)
        if folder:
            return self.open_folder(folder.group(1), opener)
        if self.actions.pending and command not in ("да", "нет"):
            self.actions.pending = None
        if command == "выключись":
            print("Выключаюсь.")
            return False
        if learn.handle(self, command, resolve) or self.actions.handle(command):
            if self.actions.pending:
                self.waiting_until = time.time() + 25  # ответить «да» можно без имени
            elif not self.actions.music_like(command):
                self.follow_until = time.time() + 10
            return True
        if command in ("да", "нет"):
            return True
        if not woke and (command.split()[0] in ("зачем", "почему") or not understand.canon(command)[1] and not self.asks(command)):
            print("Это не команда, молчу:", said)
            return True
        if command.split()[0] in QUESTIONS and not self.brain.installed():
            if self.actions.system.online():
                self.actions.search(said)
            else:
                self.actions.system.say("На такой вопрос без интернета я ответить не могу.")
            return True
        if self.talk(lambda say: self.brain.handle(command, say)):
            return True
        if command in self.aliases:
            command = "открой " + command
        verb, target = parse(command)
        if verb and not target:
            self.actions.system.say("Скажите название, например: открой хром.")
            return True
        if not verb or not target:
            self.unknown(said)
            return True
        targets = resolve(target, self.programs, self.aliases)
        if not targets:
            for known in (self.files, self.folders, places.common()):
                name = best_program(target, known, 0.8)
                if name:
                    targets = [known[name]]
                    break
        if not targets and self.inside.messenger():  # Телеграм открыт, значит это название чата
            self.inside.do_chat(target, self.inside.messenger())
            self.follow_until = time.time() + 45
            return True
        site = bool(targets) and targets[0].startswith("https://")
        if site and not self.actions.system.online():
            self.actions.problem = "Для этого нужен интернет, а сейчас его нет."
            self.actions.system.say("Сейчас нет интернета. Включите его и повторите.")
            return True
        if targets and opener(targets):
            self.actions.system.say("Открываю.")
            self.follow_until = time.time() + 20
            app = inside.app_named(target)
            if app:
                self.inside.app, self.inside.app_at = app, time.time()
        else:
            self.actions.problem = ("Я искал «%s» среди программ, игр и папок и не нашёл похожего названия. "
                                    "Скажите название так, как оно написано на экране." % target)
            if self.ask_near(said, target):
                return True
            self.actions.system.say("Не нашёл " + target)
            self.remember(said)
        return True

    def day_plan(self, said):
        """«План на день»: дата, дела, напоминания и погода одним сообщением."""
        if not tasks.PLAN.match(said):
            return False
        say, text = self.actions.system.say, tasks.plan(self.config_owner) + extras.today()
        if self.world.city and self.actions.system.online():
            def full():
                try:
                    return text + " Погода. " + world.weather(self.world.city)
                except (OSError, ValueError, KeyError, IndexError, TypeError):
                    return text
            self.world.later(full)
        else:
            say(text)
        return True

    def install_brain(self):
        """Скачивает модель для разговора без интернета."""
        say = self.actions.system.say
        if self.brain.installed():
            say("Уже установлено. Скажите: давай поговорим.")
        elif not self.actions.system.online():
            say("Один раз нужен интернет. Включите его и повторите.")
        elif shutil.disk_usage(HERE).free < 3 * 2 ** 30:
            say("Нужно три гигабайта свободного места на диске.")
        elif self.installing and self.installing.is_alive():
            say("Уже скачиваю, это долго.")
        else:
            def work():
                try:
                    done = subprocess.call([sys.executable, "-X", "utf8", "install_brain.py"], cwd=HERE) == 0
                except OSError:
                    done = False
                say("Разговор без интернета готов. Скажите: давай поговорим." if done else "Скачать не получилось. Повторите позже.")
            self.installing = threading.Thread(target=work, daemon=True)
            self.installing.start()
            say("Скачиваю, около одного гигабайта. На четырёх гигабайтах памяти разговор будет медленным. Скажу, когда готово.")
        return True

    def working(self):
        return self.skills.running() or self.inside.busy() or bool(self.disk_search)

    def stop_work(self):
        self.disk_search = 0
        done = self.skills.stop()
        done = self.inside.stop() or done
        self.follow_until = time.time() + 20
        self.actions.system.say("Остановил." if done else "Останавливаю.")

    def ask(self, question, yes, no=None, said=""):
        """Переспрашивает. Ответить «да» или «нет» можно без имени."""
        self.question = (yes, no, said, time.time() + 25)
        self.waiting_until = time.time() + 25
        self.actions.system.say(question)

    def near(self, target, known):
        """Название, которое похоже на сказанное, но не настолько, чтобы открывать без вопроса."""
        if len(target) < 4:
            return None
        ranked = sorted(((score(target, n), n) for n in known if len(n) > 2), key=lambda x: (-x[0], len(x[1])))
        return ranked[0][1] if ranked and ranked[0][0] >= 0.62 else None

    def ask_near(self, said, target):
        for name in [self.near(target, list(self.saved.items) + list(self.aliases))]:
            if name:
                self.ask("Вы сказали открыть %s? Скажите да или нет." % name, "открой " + name, said=said)
                return True
        folder = self.near(target, places.near())
        if folder:
            self.ask("Вы сказали открыть папку %s? Скажите да или нет." % folder, "открой папку " + folder, said=said)
            return True
        name = self.near(target, self.programs)
        if name:
            self.ask("Вы сказали открыть %s? Скажите да или нет." % name, "открой " + name, said=said)
        return bool(name)

    def song_named(self, said):
        """Песня из открытой папки по названию: «включи песню звёздное лето»."""
        if not self.last_folder or time.time() - self.shown_at > 900 or re.search(r"ю ?т[ую]б|папк|интернет", said) or self.wants_track(said):
            return None
        words = said.split()
        if not any(items.PLAY.match(w) for w in words) and not (any(items.VERB.match(w) for w in words) and any(items.MUSIC.match(w) for w in words)):
            return None
        name = " ".join(w for w in words if not (items.PLAY.match(w) or items.VERB.match(w) or items.MUSIC.match(w) or w in FILLERS or w in items.WITH))
        if len(name) < 4:
            return None
        songs = {}
        for path in places.media(places.real(self.last_folder)):
            title = re.sub(r"^[\d\W_]+", "", os.path.splitext(os.path.basename(path))[0])
            songs.setdefault(places.norm(title), path)
        best = best_program(name, {n: 1 for n in songs if n}, 0.78)
        return songs[best] if best else None

    def named_song(self, said, opener):
        path = self.song_named(said)
        return bool(path) and self.play_file(path, opener)

    def play_file(self, path, opener):
        self.last_item, self.playing = path, items.is_media(path)
        self.actions.local_song = os.path.basename(path) if self.playing else ""
        self.follow_until = time.time() + 20
        self.actions.system.say(("Включаю." if self.playing else "Открываю.") if opener([path]) else "Не получилось открыть.")
        return True

    def teach(self, phrase, meaning):
        """«Это значит ...»: запомнить, что имелось в виду."""
        def change(config):
            config.setdefault("phrases", {})[phrase] = meaning
        learn.update(change)
        self.phrases[phrase] = meaning
        self.last_unknown = ""
        print("Запомнил: «%s» значит «%s»" % (phrase, meaning))

    def hush(self):
        """Услышали своё имя во время музыки: выключаем звук, пока человек говорит."""
        if self.playing and not self.hushed:
            self.hushed = True
            self.actions.system.press([0xAD])

    def unhush(self):
        if self.hushed:
            self.hushed = False
            self.actions.system.press([0xAD])

    def note_playing(self, command):
        """Помнит, играет ли сейчас то, что мы включили."""
        if self.wants_track(command) or self.actions.music_like(command) or command in ("продолжи", "открой ютуб"):
            self.playing = True
        elif command in ("пауза", "выключи музыку") or command.startswith("закрой"):
            self.playing = False

    def sure(self, command):
        return self.sure_without_skills(command) or self.skills.mine(command) or self.does_more(command)

    def sure_without_skills(self, command):
        """Точно ли это команда, которую помощник умеет выполнять."""
        if re.match(r"(?:открой|зайди|зайди в|перейди в) \S{3,}", command) and self.inside.messenger():
            return True  # Телеграм перед глазами: это название чата
        if self.question and time.time() < self.question[3] and understand.canon(command)[0] in ("да", "нет"):
            return True
        if self.saved.mine(command) or self.song_named(command):
            return True
        if self.inside.sure(command) or self.last_item and AGAIN.match(command):
            return True
        if self.wants_track(command) or (self.listed and NUMBERED.search(command)):
            return True
        known, exact = understand.canon(command)
        if not exact:
            return False
        verb, target = parse(known)
        if FOLDER.match(known):
            return bool(best_program(FOLDER.match(known).group(1), self.folders, 0.72)
                        or FOLDER.match(known).group(1) in self.aliases)
        if verb and target:
            return bool(resolve(target, self.programs, self.aliases) or best_program(target, self.folders, 0.8)
                        or self.actions.music_like(known))
        return True

    def asks(self, command):
        """Похоже ли на просьбу, а не на разговор рядом с микрофоном."""
        verb, target = parse(command)
        return bool(verb) or command.split()[0] in QUESTIONS + FREE

    def folder_name(self, said):
        """Название папки из фразы: «на рабочем столе есть папка отчёты, открой её» -> «отчёты»."""
        words = said.split()
        at = [i for i, w in enumerate(words) if w.startswith("папк")][0]
        keep = lambda part: " ".join(w for w in part if w not in places.NOISE and w not in items.WITH and not items.VERB.match(w))
        return keep(words[at + 1:]) or keep(words[:at])

    def all_folders(self):
        known = dict(self.folders)
        known.update(places.common())
        known.update(places.near())
        return known

    def desktop_first(self):
        near = places.near()
        return list(near) + [n for n in self.all_folders() if n not in near]

    def list_folders(self, speak=True):
        """Папки с номерами: так откроется и та, чьё название он не может расслышать."""
        inside = places.children(places.real(self.last_folder)) if self.last_folder else []
        self.listed = (inside or [p for top in places.desktops() for p in places.children(top)])[:60]
        for i, path in enumerate(self.listed, 1):
            print("  %d. %s" % (i, os.path.basename(path)))
        self.follow_until = time.time() + 30
        if speak:
            self.actions.system.say("Список на экране. Скажите: открой папку номер, и число."
                                    if self.listed else "Папок не вижу.")
        return True

    def search_folder(self, name, opener):
        """Папки нет среди известных: ищем по всему диску в фоне."""
        ticket = self.disk_search = time.time()
        path = places.search_disk(name, translit)
        if self.disk_search != ticket:
            return  # сказали «стоп» или ищем уже другое
        self.disk_search = 0
        if path:
            self.folders[places.norm(os.path.basename(path))] = path
            self.show_folder(path, "", opener)
            return
        self.actions.problem = "Я искал папку «%s» по всему диску и не нашёл. Возможно, я неправильно расслышал название." % name
        self.last_folder = ""
        self.list_folders(speak=False)
        self.follow_until = time.time() + 30
        self.actions.system.say("Не нашёл папку " + name + (". Скажите: открой папку номер, и число из списка." if self.listed else ""))
        self.remember("открой папку " + name)

    def closable(self, target):
        """Есть ли что закрывать под таким названием. Если нет, фразу стоит переслушать."""
        target = " ".join(w for w in target.split() if w not in ("мне", "программу", "окно", "папку", "вкладку"))
        if not target or target.startswith("все"):
            return True
        names = list(self.actions.close_map) + ["ютуб", "браузер", "гугл", "гугл хром", "инстаграм", "тик ток"]
        if difflib.get_close_matches(target, names, 1, 0.8):
            return True
        return any(score(target, norm(part)) >= 0.75 for w in self.actions.system.windows() for part in (w[1], w[2]))

    def launch(self, name):
        """Открывает программу по названию для работы внутри неё."""
        targets = resolve(name, self.programs, self.aliases)
        return bool(targets and self.open_with(targets))

    def rescue(self, text):
        """Имя расслышано неверно («замок, исправь свои ошибки»): принимаем, если дальше точно команда."""
        if split_wake(text, self.wake)[0] or time.time() < max(self.waiting_until, self.follow_until):
            return text
        words = norm(text).split()
        for size in (1, 2, 3):
            rest = " ".join(words[size:])
            near = difflib.SequenceMatcher(None, "".join(words[:size]), self.wake).ratio()
            if rest and near >= 0.5 and (understand.canon(rest)[0] == "исправь свои ошибки" or self.certain(rest)):
                print("Имя расслышал неточно, но команда понятна.")
                return self.wake + " " + rest
        return text

    def certain(self, command):
        """Строже, чем sure: начинается с глагола и всё остальное известно."""
        return bool(items.VERB.match(command) or command.split()[0] in ("закрой", "выключи", "отключи", "сделай")) and self.sure(command)

    def without_number(self, said):
        """«Поставь пятую музыку на этой папке»: слово «музыка» здесь не название папки."""
        if not items.parse(said) and not re.search(r"\bэт\w+ папк", said):
            return said
        out, words = [], said.split()
        for i, word in enumerate(words):
            named = i and words[i - 1].startswith("папк") and not (self.last_folder and words[i - 1] == "папке" and items.MUSIC.match(word)) and not (i > 1 and re.match(r"эт|наш|открыт", words[i - 2]))
            if named or not (items.ordinal(word) or items.MUSIC.match(word) or word.startswith("последн")
                             or items.THING.match(word) and not word.startswith("папк")):
                out.append(word)
        return " ".join(out)

    def said_folder(self, said, command):
        """Папка, если во фразе просят её открыть, даже так: «на рабочем столе есть папка музыка, открой её»."""
        words = self.without_number(said).split()
        asked = any(w.startswith("папк") for w in words)
        other = re.search(r"\b(?:закр|убери|удали|созда|что|какая|какие|почему|зачем|номер)", said) or command == "ты открыл папку"
        if not (re.search(r"\b(?:откр|зайд|включ|постав|запуст)", said) or asked and not other) or re.search(r"\b(?:ю ?т[ую]б|когда я)", said):
            return None
        if command in ("ты открыл папку", "что в папке") or command in self.aliases or command.replace("открой ", "", 1) in self.aliases:
            return None
        if not asked and len(words) < 3:
            return None
        path = places.match(" ".join(w for w in words if w != self.wake), self.all_folders(), translit, strict=not asked)
        if not path and asked:  # «открой папку и утро» вместо «интро»: сравниваем слитно
            tail = [i for i, w in enumerate(words) if w.startswith("папк")][-1]
            said_name = "".join(w for w in words[tail + 1:] if not items.VERB.match(w) and w not in ("его", "ее", "эту"))
            near = {name.replace(" ", ""): p for name, p in places.near().items()}
            close = difflib.get_close_matches(said_name, near, 1, 0.75) if len(said_name) > 3 else []
            return near[close[0]] if close else None
        if path and asked:
            name = self.folder_name(" ".join(words)).split()
            parts = places.norm(os.path.basename(path)).split()
            heard = [w for w in name if any(max(places.same_word(w, p), places.same_word(translit(w), places.spoken(p))) >= 0.7 for p in parts)]
            if 1 < len(name) <= 3 and heard and len("".join(heard)) * 2 < len("".join(name)):
                return None  # совпало только одно слово из названия: пусть поищет по диску точнее
        return path

    def show_folder(self, path, command, opener):
        if number_in(command) and self.last_folder and not items.rows(places.real(path)):
            path = self.last_folder  # названа пустая папка, а номер просят из открытой
        self.last_folder, self.shown_at, self.last_number = path, time.time(), 0
        self.follow_until = time.time() + 20
        number = self.wants_track(command)
        if not number and re.search(r"\b(?:включ|постав)", command):
            number = 1
        if number:
            return self.track(command, opener, number)
        print("Папка:", path)
        opened = opener([path])
        self.print_rows(items.rows(places.real(path)))
        self.actions.system.say("Открываю папку." if opened else "Не получилось открыть папку.")
        return True

    @staticmethod
    def print_rows(found):
        for i, item in enumerate(found[:60], 1):
            print("  %d. %s" % (i, os.path.basename(item)))

    def current(self):
        """(папка, сортировка): та, что открыта на экране сверху, иначе последняя названная."""
        folder = places.real(self.last_folder) if self.last_folder else ""
        try:
            views = items.views()
            tops = [w[0] for w in self.actions.system.windows() if w[2].lower() == "explorer.exe"]
        except Exception:
            views, tops = {}, []
        for path, sort in views.values():
            if folder and os.path.normcase(path) == os.path.normcase(folder) and time.time() - self.shown_at < 20:
                return folder, sort
        if not folder or time.time() - self.shown_at >= 20:
            for hwnd in tops:
                if hwnd in views and os.path.isdir(views[hwnd][0]):
                    return views[hwnd]
        return folder, ""

    def tell_folder(self):
        folder, sort = self.current()
        found = items.rows(folder, sort) if folder else []
        self.print_rows(found)
        self.follow_until = time.time() + 30
        self.actions.system.say("В папке %d. Список на экране. Скажите номер, что открыть." % len(found) if found
                                else "Папка пустая." if folder else "Сначала скажите: открой папку, и её название.")
        return True

    def wants_track(self, command):
        """Номер песни или файла в папке: «поставь пятую музыку на этой папке». 0, если просят не это."""
        if re.search(r"\b(?:закр|запомни|напомни|сделал)", command):
            return 0
        if self.last_number and re.search(r"\bследующ", command) and any(items.MUSIC.match(w) for w in command.split()):
            return self.last_number + 1
        asked = items.parse(command)
        if asked:
            number, _, rest = asked
            name = places.norm(os.path.basename(self.last_folder.rstrip("\\/"))).split() if self.last_folder else []
            rest = [w for w in rest if not any(places.same_word(w, part) >= 0.75 for part in name)]
            words = command.split()
            thing = any(items.MUSIC.match(w) or items.THING.match(w) for w in words)
            # лишние слова прощаем, только если ясно, что речь о файле в папке
            return number if not rest or (thing and len(rest) <= 2 and any(w.startswith("папк") for w in words)) else 0
        words = command.split()
        here = any(w in understand.CONTEXT for w in words) or (
            re.search(r"\bэт\w+ папк", command) and any(items.PLAY.match(w) for w in words))
        recent = self.last_folder and time.time() - self.shown_at < 90 and command in (
            "поставь музыку", "включи музыку", "поставь песню", "включи песню", "открой музыку")
        if any(items.VERB.match(w) for w in words) and any(items.MUSIC.match(w) for w in words) and " ютуб" not in " " + command:
            return 1 if here or recent and places.media(places.real(self.last_folder)) else 0
        return 0

    def track(self, command, opener, number=0):
        """Открывает файл по номеру. Музыку считает только среди песен, остальное по строкам папки."""
        known = number
        number = number or self.wants_track(command)
        if not number:
            return False
        say = self.actions.system.say
        folder, sort = (places.real(self.last_folder), "") if known else self.current()
        mine = places.real(self.last_folder) if self.last_folder else ""
        if folder and mine and folder != mine and not items.rows(folder):
            folder, sort = mine, ""  # сверху пустая папка, а просили из той, что открывали
        words = command.split()
        music = any(items.MUSIC.match(w) for w in words) or any(items.PLAY.match(w) for w in words) or known
        if not folder and any(items.MUSIC.match(w) for w in words):
            folder = places.common().get("музыка", "")
        if not folder:
            say("Сначала скажите: открой папку, и её название.")
            return True
        self.last_folder = folder
        found = items.rows(folder, sort)
        chosen = []
        if music:
            chosen = [p for p in found if items.is_media(p)] or places.media(folder)
        elif any(w.startswith("папк") for w in words) and not re.search(r"\bэт\w+ папк|\b(?:на|в) (?:\w+ )?папк", command):
            chosen = [p for p in found if os.path.isdir(p)]
        chosen = chosen or found  # песен нет: открываем просто строку с этим номером
        self.follow_until = time.time() + 20
        if not chosen:
            self.actions.problem = "Папка %s пустая." % os.path.basename(folder)
            say("Папка %s пустая." % os.path.basename(folder))
            return True
        if number > len(chosen):
            self.print_rows(chosen)
            self.actions.problem = "В папке %s их всего %d." % (os.path.basename(folder), len(chosen))
            say(self.actions.problem)
            return True
        item = chosen[number - 1 if number > 0 else -1]
        print("Открываю:", os.path.basename(item))
        if os.path.isdir(item):
            return self.show_folder(item, "", opener)
        self.last_number = chosen.index(item) + 1
        self.playing = items.is_media(item)
        self.last_item = item
        self.actions.local_song = os.path.basename(item) if self.playing else ""
        if opener([item]):
            say("Включаю." if self.playing else "Открываю.")
        else:
            self.actions.problem = "Windows не знает, какой программой открыть файл " + os.path.basename(item)
            say("Файл нашёл, но Windows не смог его открыть.")
        return True

    def open_folder(self, name, opener):
        targets = []
        if name in self.aliases:
            targets = [t for t in resolve(name, {}, self.aliases) if os.path.isdir(t)]
        if not targets and difflib.SequenceMatcher(None, name, self.wake).ratio() >= 0.8:
            targets = [HERE]
        known = self.all_folders()
        best = best_program(name, known, 0.75)
        if not targets and best:
            targets = [known[best]]
        if targets:
            return self.show_folder(targets[0], "", opener)
        def search():
            self.actions.system.say("Ищу по всему диску.")
            threading.Thread(target=self.search_folder, args=(name, opener), daemon=True).start()
        near = self.near(name, places.near())
        if near:
            self.ask("Вы сказали открыть папку %s? Скажите да или нет." % near, "открой папку " + near, search, "открой папку " + name)
        else:
            search()
        return True

    def index(self):
        """Собирает в фоне программы, игры, папки и файлы, чтобы не задерживать запуск."""
        try:
            self.folders = places.near()
            self.files = places.desktop_files()
            for found in (store_apps(), places.steam_games()):
                for name, target in found.items():
                    self.programs.setdefault(name, target)
            self.folders = places.folders()
        except Exception as error:
            print("Не всё нашёл на диске:", error)

    def watch_updates(self):
        """Сам узнаёт о новой версии. Одну и ту же версию сам пробует только один раз."""
        time.sleep(15)
        while True:
            try:
                number = updater.newer(VERSION)
                if number and not updater.tried(number):
                    self.newer = number
            except Exception as error:
                print("Проверка обновлений:", error)
            self.check_now.wait(300)  # когда появится интернет, проверит сразу
            self.check_now.clear()

    def self_update(self):
        """True, если обновился и пора перезапуститься. Во время работы и музыки не мешает."""
        if self.dictation.on or self.skills.recording() or self.skills.running() or self.clean.showing():
            return False  # не перебиваем диктовку, обучение и уборку
        now = time.time()
        if (not self.newer or self.playing or self.brain.chatting or now - self.woke_at < 45
                or self.working() or now < max(self.waiting_until, self.follow_until)):
            return False
        updater.mark(self.newer)
        self.newer = 0
        if updater.update(VERSION) != "new":
            return False
        self.actions.system.say_wait("Вышла исправленная версия. Обновляюсь.")
        self.restart = True
        return True

    def fix(self):
        """Проверяет себя и берёт исправленную версию, если она есть. False: надо перезапуститься."""
        say = self.actions.system
        say.say("Проверяю себя.")
        voice.prepare()
        self.programs.update(find_programs(shortcut_dirs()))
        threading.Thread(target=self.index, daemon=True).start()
        if not self.actions.system.online():
            say.say("Голос и список программ проверил. Для новой версии нужен интернет.")
            return True
        result = updater.update(VERSION)
        if result == "new":
            say.say_wait("Скачал исправленную версию. Перезапускаюсь.")
            self.restart = True
            return False
        say.say({"same": "Голос и список программ проверил. У меня уже последняя версия.",
                 "none": "Голос и список программ проверил. Новых исправлений пока нет."}.get(
                     result, "Голос и список программ проверил, но новую версию скачать не получилось."))
        return True

    def unknown(self, said):
        self.actions.problem = "Я не понял слова: %s. Повторите чуть медленнее." % said
        self.follow_until = time.time() + 12  # повторить можно сразу, без имени
        self.actions.system.say("Я услышал: %s. Такой команды не знаю. Повторите, или научите: скажите, это значит, и что сделать." % " ".join(said.split()[:8]))
        self.follow_until = self.unknown_at = time.time() + 40
        print("Не понял:", said)
        print("Можно научить: «это значит открой хром потом открой телеграм»")
        self.remember(said)

    def remember(self, said):
        """Непонятое копится в файле, чтобы потом добавить эти команды."""
        self.last_unknown = said
        self.unknown_at = time.time()
        try:
            with open(os.path.join(HERE, "ne_ponyal.txt"), "a", encoding="utf-8") as f:
                f.write(said + "\n")
        except OSError:
            pass

    def clear(self, text):
        """Понятна ли фраза без второго прослушивания."""
        woke, command = split_wake(text, self.wake)
        if inside.STOP.match(command) and self.working():
            return True
        if not woke and time.time() > self.waiting_until:
            return True  # говорили не с нами
        if not command or self.brain.chatting:
            return True
        if command in self.phrases or MEANT.match(command) or self.wants_track(command) and (items.parse(command) or "следующ" in command):
            return True
        if self.saved.mine(command) or self.song_named(command) or self.skills.mine(command) or self.does_more(command):
            return True
        if self.inside.plan(command) or self.last_item and AGAIN.match(command):
            return True
        command, known = understand.canon(command)
        if self.said_folder(command, command) or NUMBERED.search(command):
            return True
        if FOLDER.match(command):
            return bool(best_program(FOLDER.match(command).group(1), self.all_folders(), 0.75))
        if command.startswith("закрой "):
            return self.closable(command[7:])
        if command in self.aliases:
            return True
        verb, target = parse(command)
        if verb and target:
            return bool(resolve(target, self.programs, self.aliases) or best_program(target, self.files, 0.8)
                        or best_program(target, self.folders, 0.8) or self.actions.music_like(command))
        if time.time() - self.shown_at < 90 and items.VERB.match(command):
            return False  # папка открыта, скорее всего назвали номер: переслушаем
        return known or command.split()[0] in QUESTIONS + FREE


def choose(assistant, old, pair):
    """Выбирает из услышанного двумя ушами. Имя должно быть слышно и без подсказки, чтобы не откликаться на чужой разговор."""
    if not pair:
        return old
    new, plain = pair
    near = lambda text: any(difflib.SequenceMatcher(None, part, assistant.wake).ratio() >= 0.6 for ws in [norm(text).split()[:12]]
                            for part in ws + [a + b for a, b in zip(ws, ws[1:])])
    if split_wake(new, assistant.wake)[0] and not (near(plain) or near(old)):
        new = plain

    def good(text):
        woke, command = split_wake(text, assistant.wake)
        return bool(command) and (woke or time.time() < max(assistant.waiting_until, assistant.follow_until)) and assistant.clear(
            text if woke else assistant.wake + " " + text)
    for text in (new, old, plain):
        if good(text):
            return text
    return new if split_wake(new, assistant.wake)[0] or not split_wake(old, assistant.wake)[0] else old


def second_try(make, chunks, assistant, text):
    """Слушает ту же запись ещё раз, выбирая только из известных команд."""
    recognizer = make()
    for chunk in chunks:
        recognizer.AcceptWaveform(chunk)
    again = json.loads(recognizer.FinalResult()).get("text", "")
    if "[unk]" in again:
        again = " ".join(again.replace("[unk]", " ").split())
    woke, command = split_wake(again, assistant.wake)
    if not command and not woke:
        return text
    if not woke:
        again = assistant.wake + " " + command
    if command and assistant.clear(again):
        print("Понял как:", command)
        return again
    return text


class Waiter:
    """Когда играет музыка, тишины нет и конец фразы не слышен. Тогда сами решаем, что команда сказана."""

    def __init__(self, assistant):
        self.assistant = assistant
        self.reset()

    def reset(self):
        self.last, self.same, self.since = "", 0, 0

    def ready(self, partial, length):
        """Вызывается четыре раза в секунду."""
        woke, command = split_wake(partial, self.assistant.wake)
        if woke:
            self.assistant.hush()
        if woke or (command and time.time() < self.assistant.waiting_until):
            self.since += 1
            self.same = self.same + 1 if command == self.last else 0
            self.last = command
            return self.same >= 5 or self.since >= 24
        return length >= 60  # пятнадцать секунд без обращения: начинаем слушать заново


def key_pressed():
    """F9: слушать команду без имени, когда музыка громкая."""
    try:
        import ctypes
        return bool(ctypes.windll.user32.GetAsyncKeyState(0x78) & 0x8001)
    except AttributeError:
        return False


def microphone_check(peaks):
    if max(peaks) < 300:
        print("ВНИМАНИЕ: микрофон почти ничего не слышит. Проверьте, что он включён в настройках звука Windows.")


def listen(assistant):
    import array
    import sounddevice as sd
    from vosk import KaldiRecognizer, Model, SetLogLevel

    SetLogLevel(-1)
    os.chdir(HERE)  # Vosk не читает пути с русскими буквами, поэтому путь относительный
    device = sd.query_devices(kind="input")
    print("Микрофон:", device["name"])
    rate = int(device["default_samplerate"])
    model = Model("model")
    recognizer = KaldiRecognizer(model, rate)
    audio = queue.Queue()

    def careful():
        names = [n for n in assistant.aliases if all(c.isalpha() or c == " " for c in n)]
        return KaldiRecognizer(model, rate, json.dumps(
            understand.grammar(assistant.wake, names, [n for n in assistant.desktop_first() if all(c.isalpha() or c == " " for c in n)][:1500],
                              [n for n in assistant.saved.items if all(c.isalpha() or c == " " for c in n)]),
            ensure_ascii=False))

    def words():
        return understand.hints(assistant.wake, list(assistant.skills.known) + list(assistant.saved.items) + list(assistant.aliases), assistant.desktop_first())

    def callback(data, frames, when, status):
        audio.put(None if voice.busy() else bytes(data))  # свою речь не слушаем

    chunks, peaks = [], []
    waiter = Waiter(assistant)
    with sd.RawInputStream(samplerate=rate, blocksize=rate // 4, dtype="int16", channels=1, callback=callback):
        print("Готов. Скажите: «%s, открой телеграм»" % assistant.wake.capitalize())
        print("Если играет громкая музыка: нажмите F9 и скажите команду без имени.")
        while True:
            data = audio.get()
            if assistant.newer and assistant.self_update():
                assistant.brain.stop()
                return
            if key_pressed() and time.time() > assistant.waiting_until - 13:
                print("Слушаю команду (F9)...")
                assistant.waiting_until = time.time() + 15
                assistant.playing = True
                assistant.hush()
                recognizer.Reset()
                chunks = []
                waiter.reset()
                continue
            if data is None:
                if chunks:
                    chunks = []
                    recognizer.Reset()
                continue
            if peaks is not None:
                peaks.append(max(map(abs, array.array("h", data))))
                if len(peaks) >= 60:  # первые 15 секунд
                    microphone_check(peaks)
                    peaks = None
            if assistant.hushed and assistant.waiting_until < time.time() and not waiter.since:
                assistant.unhush()  # команды так и не было
            chunks = (chunks + [data])[-120 if assistant.dictation.on else -60:]
            ended = recognizer.AcceptWaveform(data)
            early = False
            if not ended:
                early = waiter.ready(json.loads(recognizer.PartialResult()).get("partial", ""), len(chunks))
            if assistant.dictation.on:
                early = len(chunks) >= 110  # длинную речь записываем частями
            if ended or early:
                text = json.loads(recognizer.FinalResult() if early else recognizer.Result()).get("text", "")
                waiter.reset()
                if assistant.dictation.on:
                    pair = assistant.ear.hear(chunks, rate, []) if chunks and text else None
                    text = pair[1] if pair and pair[1] else text
                    if text:
                        print("Записал:", text)
                        assistant.handle(text)
                    chunks = []
                    continue
                if assistant.ear.ready and chunks and (text or max(map(abs, array.array("h", b"".join(chunks)))) > 1500):
                    text = choose(assistant, text, assistant.ear.hear(chunks, rate, words()))
                if text:
                    print("Услышал:", text)
                    text = assistant.rescue(text)
                    if not assistant.clear(text):
                        text = second_try(careful, chunks, assistant, text)
                if assistant.hushed:
                    woke, command = split_wake(text, assistant.wake)
                    if woke and command and not assistant.clear(text):
                        text = assistant.wake  # после имени попали слова песни: ждём саму команду в тишине
                    elif command:
                        assistant.unhush()
                if text:
                    if not assistant.handle(text):
                        assistant.brain.stop()
                        return
                chunks = []
                if assistant.flush:
                    assistant.flush = False
                    while not audio.empty():
                        audio.get()
                    recognizer.Reset()


VERSION = "16"


def only_one():
    """Не даёт работать двум помощникам сразу: они мешают друг другу."""
    import socket
    lock = socket.socket()
    try:
        lock.bind(("127.0.0.1", 47613))
    except OSError:
        print("Азамат уже запущен в другом окне. Закройте то окно и запустите снова.")
        return None
    return lock


def settled():
    """Новая версия проработала минуту: значит, возвращать старую не нужно."""
    time.sleep(60)
    if os.path.exists(updater.FLAG):
        os.remove(updater.FLAG)


def main():
    lock = only_one()
    if not lock:
        return
    print("Азамат, версия", VERSION, "| папка:", HERE)
    programs = find_programs(shortcut_dirs())
    if "--list" in sys.argv:
        print("\n".join(sorted(programs)) or "Ярлыки не найдены.")
        return
    config = load_config()
    assistant = Assistant(config, programs)
    threading.Thread(target=assistant.index, daemon=True).start()
    if voice.ready():
        voice.prepare()
    else:
        threading.Thread(target=voice.prepare, daemon=True).start()
    updated = "Я обновился, теперь версия %s. " % VERSION if os.path.exists(updater.FLAG) else ""
    assistant.actions.system.say(updated + tasks.greeting(config.get("owner", "")))
    threading.Thread(target=assistant.watch_updates, daemon=True).start()
    extras.start(assistant.actions.system.say)
    channel.watch(assistant.actions.system.say, assistant.check_now.set)
    assistant.inside.background = True
    health.watch(assistant.actions.system.say)
    threading.Thread(target=assistant.ear.prepare, daemon=True).start()
    threading.Thread(target=settled, daemon=True).start()
    threading.Thread(target=voice.idle_watch, daemon=True).start()
    try:
        listen(assistant)
    finally:
        assistant.unhush()
        assistant.ear.stop()
        voice.stop()
        lock.close()
    if assistant.restart:
        sys.stdout.flush()
        os._exit(updater.RESTART)


def crashed(error):
    """Вместо страшного текста: записать причину, попробовать взять исправленную версию или доставить библиотеки."""
    import traceback
    text = "".join(traceback.format_exception(type(error), error, error.__traceback__))
    try:
        with open(os.path.join(HERE, "error.txt"), "w", encoding="utf-8") as f:
            f.write("Версия %s\n%s" % (VERSION, text))
    except OSError:
        pass
    voice.stop()
    if isinstance(error, ImportError):
        print("Не хватает библиотеки. Сейчас доставлю.")
        return 43
    if channel.online() and updater.update(VERSION) == "new":
        print("Нашёл исправленную версию, перезапускаюсь.")
        return updater.RESTART
    print("\nАзамат остановился. Причина записана в файл error.txt, пришлите его.")
    print("Коротко:", type(error).__name__, error)
    if type(error).__name__ == "PortAudioError" or "device" in str(error).lower():
        print("Похоже, Windows не видит микрофон. Подключите его и запустите снова.")
    return 1


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as error:
        code = crashed(error)
        sys.stdout.flush()
        os._exit(code)
