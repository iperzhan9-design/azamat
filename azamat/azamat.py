# -*- coding: utf-8 -*-
"""Азамат: офлайн голосовой помощник. Выполняет команды по голосу."""
import difflib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import channel
import extras
from brain import Brain
import health
import learn
import places
import tasks
import understand
import updater
import voice
from actions import Actions, System

HERE = os.path.dirname(os.path.abspath(__file__))
VERBS = ("открой", "открыть", "зайди", "зайти", "запусти", "запустить", "включи", "включить")
FILLERS = ("в", "во", "на", "мне", "игру", "игра", "программу", "приложение", "пожалуйста", "так", "а", "ну")
ORDER = {}
for _i, _w in enumerate("перв втор трет четверт пят шест седьм восьм девят десят одиннадцат двенадцат тринадцат четырнадцат "
                        "пятнадцат шестнадцат семнадцат восемнадцат девятнадцат двадцат".split(), 1):
    ORDER[_w] = _i
ORDER["тридцат"] = 30
TRACK = re.compile(r"\b(?:музык|песн|трек|файл|видео|клип|ролик)")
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
        self.follow_until = 0
        self.playing = False  # мы включили музыку или видео
        self.hushed = False  # звук временно заглушён, чтобы расслышать команду
        self.phrases = config.get("phrases", {})
        self.folders, self.files = {}, {}
        self.brain = Brain(config.get("owner", ""))
        self.actions = Actions(system or System(), config.get("close", {}), config.get("channels", {}))
        self.actions.score = score

    def talk(self, action):
        """Разговор: говорим до конца, потом выбрасываем услышанное, чтобы не отвечать самому себе."""
        def say(text):
            self.flush = True
            self.actions.system.say_wait(text)
        return action(say)

    def handle(self, text, opener=open_first):
        woke, command = split_wake(text, self.wake)
        if self.brain.chatting and not woke:
            self.talk(lambda say: self.brain.handle(command, say) or self.brain.reply(command, say))
            return True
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
        command, _ = understand.canon(self.phrases.get(command, command))
        self.note_playing(command)
        if command == "исправь свои ошибки":
            return self.fix()
        if command == "почему не вышло":
            self.actions.system.say(self.actions.problem or "Всё, что вы просили, получилось. Скажите, что сделать.")
            return True
        if self.track(command, opener):
            return True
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
            for known in (self.files, self.folders):
                name = best_program(target, known, 0.8)
                if name:
                    targets = [known[name]]
                    break
        if targets and opener(targets):
            self.actions.system.say("Открываю.")
            self.follow_until = time.time() + 10
        else:
            self.actions.problem = ("Я искал «%s» среди программ, игр и папок и не нашёл похожего названия. "
                                    "Скажите название так, как оно написано на экране." % target)
            self.actions.system.say("Не нашёл " + target)
            self.remember(said)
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
        elif command == "пауза" or command.startswith("закрой"):
            self.playing = False

    def sure(self, command):
        """Точно ли это команда, которую помощник умеет выполнять."""
        if self.wants_track(command):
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

    def wants_track(self, command):
        """Номер песни или файла в открытой папке: «включи здесь десятую песню». 0, если это не о том."""
        words = command.split()
        place = any(w in understand.CONTEXT for w in words) or "папк" in command
        if not TRACK.search(command) and not place:
            return 0
        if " ютуб" in " " + command or not re.search(r"\b(?:включ|постав|откро|найд|запуст|сыгр)", command):
            return 0
        for word in words:
            if word.isdigit() and 0 < int(word) < 1000:
                return int(word)
            stem = re.sub(r"(?:ую|ой|ый|ий|ью|ое|ье|ая|ья)$", "", word)
            if stem != word and stem in ORDER:
                tens = {"двадцать": 20, "тридцать": 30}
                return ORDER[stem] + max([tens.get(w, 0) for w in words] if ORDER[stem] < 10 else [0])
        return 1 if place and TRACK.search(command) and any(w in understand.CONTEXT for w in words) else 0

    def track(self, command, opener):
        number = self.wants_track(command)
        if not number:
            return False
        say = self.actions.system.say
        folder = self.last_folder or self.folders.get("music", "")
        if not folder:
            say("Сначала скажите: открой папку, и её название.")
            return True
        files = places.media(folder)
        if number > len(files):
            self.actions.problem = "В этой папке песен и видео: %d." % len(files)
            say("В папке их только %d." % len(files) if files else "В этой папке нет песен и видео.")
        elif opener([files[number - 1]]):
            print("Включаю:", os.path.basename(files[number - 1]))
            say("Включаю.")
        return True

    def open_folder(self, name, opener):
        targets = []
        if name in self.aliases:
            targets = [t for t in resolve(name, {}, self.aliases) if os.path.isdir(t)]
        if not targets and difflib.SequenceMatcher(None, name, self.wake).ratio() >= 0.8:
            targets = [HERE]
        best = best_program(name, self.folders, 0.72)
        if not targets and best:
            targets = [self.folders[best]]
        if targets and opener(targets):
            self.last_folder = targets[0]
            self.follow_until = time.time() + 15
            self.actions.system.say("Открываю.")
        else:
            self.actions.problem = "Папки с похожим названием я не нашёл. Назовите её так, как она подписана."
            self.actions.system.say("Не нашёл папку " + name)
            self.remember("открой папку " + name)
        return True

    def index(self):
        """Собирает в фоне программы, игры, папки и файлы, чтобы не задерживать запуск."""
        try:
            for found in (store_apps(), places.steam_games()):
                for name, target in found.items():
                    self.programs.setdefault(name, target)
            self.files = places.desktop_files()
            self.folders = places.folders()
        except Exception as error:
            print("Не всё нашёл на диске:", error)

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
        self.actions.problem = "Я не понял слова: %s. Я знаю только простые команды, например: открой хром." % said
        self.actions.system.say("Не понял. Скажите проще, например: открой хром.")
        print("Не понял:", said)
        print("Можно научить: «Азамат, это значит открой ютуб»")
        self.remember(said)

    def remember(self, said):
        """Непонятое копится в файле, чтобы потом добавить эти команды."""
        self.last_unknown = said
        try:
            with open(os.path.join(HERE, "ne_ponyal.txt"), "a", encoding="utf-8") as f:
                f.write(said + "\n")
        except OSError:
            pass

    def clear(self, text):
        """Понятна ли фраза без второго прослушивания."""
        woke, command = split_wake(text, self.wake)
        if not woke and time.time() > self.waiting_until:
            return True  # говорили не с нами
        if not command or self.brain.chatting:
            return True
        if command in self.phrases or MEANT.match(command) or self.wants_track(command):
            return True
        command, known = understand.canon(command)
        if FOLDER.match(command):
            return True
        if command in self.aliases:
            return True
        verb, target = parse(command)
        if verb and target:
            return bool(resolve(target, self.programs, self.aliases) or best_program(target, self.files, 0.8)
                        or best_program(target, self.folders, 0.8) or self.actions.music_like(command))
        return known or command.split()[0] in QUESTIONS + FREE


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
        return KaldiRecognizer(model, rate, json.dumps(understand.grammar(assistant.wake, names), ensure_ascii=False))

    def callback(data, frames, when, status):
        audio.put(None if voice.busy() else bytes(data))  # свою речь не слушаем

    chunks, peaks = [], []
    waiter = Waiter(assistant)
    with sd.RawInputStream(samplerate=rate, blocksize=rate // 4, dtype="int16", channels=1, callback=callback):
        print("Готов. Скажите: «%s, открой телеграм»" % assistant.wake.capitalize())
        while True:
            data = audio.get()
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
            chunks = (chunks + [data])[-60:]
            ended = recognizer.AcceptWaveform(data)
            early = False
            if not ended:
                early = waiter.ready(json.loads(recognizer.PartialResult()).get("partial", ""), len(chunks))
            if ended or early:
                text = json.loads(recognizer.FinalResult() if early else recognizer.Result()).get("text", "")
                waiter.reset()
                if text:
                    print("Услышал:", text)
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


VERSION = "7"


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
    assistant.actions.system.say(tasks.greeting(config.get("owner", "")))
    extras.start(assistant.actions.system.say)
    channel.watch(assistant.actions.system.say)
    health.watch(assistant.actions.system.say)
    threading.Thread(target=settled, daemon=True).start()
    threading.Thread(target=voice.idle_watch, daemon=True).start()
    try:
        listen(assistant)
    finally:
        assistant.unhush()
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
