"""Работа внутри открытой программы: искать, открыть чат, написать текст, нажать кнопку."""
import difflib
import re
import threading
import time
import urllib.parse

import extras
import items
import names

MESSENGERS = {"телеграм": "telegram", "ватсап": "whatsapp"}
NAMED = re.compile(r"(?:^| )(?:в |на |во )?(?:(телегр\w*|телег[еуа]|тг)|(ват ?сап\w*|вац ?ап\w*|вот ?сап\w*))(?= |$)")
FIND = re.compile(r"^(?:найди|найти|ищи|поищи|поискай|искать|поиск|(?:напиши|набери|введи) в поиск\w*) ?(.*)$")
CHAT = re.compile(r"^(?:открой|открыть|зайди|найди и открой|перейди)(?: в| на)? (?:чат|канал|группу|группа|диалог|переписку|бота|бот|контакт)(?: с| со)? (.+)$")
OPEN = re.compile(r"^(?:открой|открыть|зайди|перейди)(?: в| на)? (.+)$")
WRITE = re.compile(r"^(?:напиши|напечатай|введи|набери|пиши) (?:текст |сообщение |ему |ей |им )?(.+)$")
ENTERING = re.compile(r"^(?:открой|зайди|открыть|перейди|запусти)(?: мне)?(?: в| на)? (?:телегр\w*|телег[еуа]|тг|ват ?сап\w*|вац ?ап\w*)(?: (?:и|там|потом|в|на))* (?=\S)")
STARTS = re.compile(r"^(?:откр|зайд|перейд|найд|найт|ищи|поищ|напиш|напеч|введи|набери|отправ|нажм|листай|покажи)")
AND_WRITE = re.compile(r"^(.+?)(?: и)?(?: там| ему| ей| им| туда)* (?:напиши|напечатай|пиши|отправь|скажи)(?: там| ему| ей| им| туда| сообщение| текст)* (.+)$")
WRITE_TO = re.compile(r"^(?:напиши|отправь)(?: сообщение)?(?: в| для)? (?:чат |группу |канал )?(.+?) (?:сообщение|текст|что) (.+)$")
SEND = re.compile(r"^(?:отправь|отправить|отошли|отправляй)(?: сообщение| это| его| ему| ей)?$")
PRESS = re.compile(r"^(?:нажми|нажать|нажимай|кликни|щелкни|ткни)(?: на| по)?(?: кнопку| кнопка| клавишу| цифру| число| номер)?(?: (.+))?$")
SCROLL = re.compile(r"^(?:листай|прокрути|пролистай|крути)(?: \w+)? (вниз|вверх)$|^(?:листай|прокрути|пролистай)$")
GRID = re.compile(r"^(?:покажи|открой|включи) (?:сетку|сетка|цифры|числа|номера)$")
HERE = re.compile(r"(?:^| )(?:там|здесь|тут|внутри)(?= |$)")
AWAY = re.compile(r"\b(?:интернет\w*|гугл\w*|папк\w*)\b|(?:^|\s)(?:на|в|по) ю ?т[ую]б\w*")
ENTER, ESC, DOWN, UP = 0x0D, 0x1B, 0x28, 0x26
KEYS = {"энтер": [ENTER], "интер": [ENTER], "ввод": [ENTER], "пробел": [0x20], "назад": [ESC], "эскейп": [ESC], "отмена": [ESC],
        "отмену": [ESC], "таб": [9], "вниз": [DOWN], "вверх": [UP], "влево": [0x25], "вправо": [0x27],
        "удалить букву": [8], "стереть": [8], "копировать": [0x11, 0x43], "вставить": [0x11, 0x56],
        "сохранить": [0x11, 0x53], "отменить": [0x11, 0x5A]}
COLUMNS, ROWS = 16, 12
CALL = re.compile(r"^(?:позвони|позвонить|набери номер|звони)(?: мне)? (?:контакту |человеку )?(.+)$")
TOPIC = re.compile(r"^(?:открой|зайди|перейди|покажи)(?: мне)?(?: в| на)? (?:тему|тема|топик|раздел) (.+)$")
UNREAD = re.compile(r"^(?:(?:прочитай|читай|прочти|зачитай|покажи|скажи|проверь|есть|какие|что|ли|мне|у|меня|там|вслух) )*"
                    r"(?:нов\w+|непрочитанн\w+|последние) сообщени\w+$|^(?:кто|что) мне (?:написал|написали|пишет|пишут)$")
CALL_BUTTON = ("call", "звонок", "позвонить", "қоңырау")
KIND = re.compile(r"^(?:channel|group|bot|service notifications|канал|группа|бот|сервисные уведомления|топ|арна|топ чат), ?", re.I)
TOPIC_ROW = re.compile(r"^(?:topic|тема|топик) (.+)$", re.I)
COUNT = re.compile(r"^(\d+) (?:new messages?|нов\w+ сообщени\w+|непрочитанн\w+(?: сообщени\w+)?)$", re.I)
SERVICE = re.compile(r"^(?:received|sent|sending|failed|online|pinned|muted|premium|verified|mentioned|получено|отправлено|в сети|онлайн|закрепл\w+|"
                     r"без звука|верифицирован\w*|подтвержд\w+|упоминани\w+|вас упомянули|.{0,12}\d{1,2}:\d{2}.{0,4}|\d{1,2}\.\d{1,2}\.\d{2,4})$", re.I)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
NOT_CHAT = ("explorer.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "browser.exe", "brave.exe")
STOP = re.compile(r"^(?:(?:все|ну|давай) )*(?:стоп|хватит|прекрати|прекращай|остановись|останови|перестань|отмена|отмени|не ищи|не надо)"
                  r"(?: (?:поиск|искать|это|все|пожалуйста|стоп))*$")
ROW = re.compile(r"^(?:строк\w*|строч\w*|параграф\w*|ряд\w*|пункт\w*|чат\w*|групп\w*|канал\w*|диалог\w*|сверху|списк\w*|по|счету|"
                 r"в|на|из|открой|открыть|открывай|зайди|перейди|нажми|там|мне|его|ее|и|номер|пожалуйста)$")


class Stopped(Exception):
    """Человек сказал «стоп»."""


def row(text):
    """Номер строки в списке чатов: «открой четвертую строку», «строка четвертая, открой»."""
    words = text.split()
    numbers = [items.ordinal(w) for w in words if items.ordinal(w)]
    if len(numbers) != 1 or not 0 < numbers[0] <= 30:
        return 0
    rest = [w for w in words if not items.ordinal(w)]
    acts = any(re.match(r"откр|зайд|перейд|нажми", w) for w in rest)
    return numbers[0] if acts and all(ROW.match(w) for w in rest) else 0


def clean(text):
    text = HERE.sub(" ", NAMED.sub(" ", text))
    text = re.sub(r"^(?:\s*(?:мне|пожалуйста|и|теперь|потом|еще|а|ну|давай)\b)+", "", " ".join(text.split()))
    text = re.sub(r"^(в|на) (?=\S)", "", text.strip())
    return " ".join(text.split())


def app_named(text):
    found = NAMED.search(text)
    return ("telegram" if found.group(1) else "whatsapp") if found else ""


def as_number(text):
    words = text.split()
    value, end = extras.number(words, 0)
    if value and end == len(words):
        return value
    if len(words) <= 3:
        total = 0
        for word in words:
            total += items.ordinal(word) or items.TENS.get(word, 0)
            if not (items.ordinal(word) or word in items.TENS):
                return 0
        return total
    return 0


class Inside:
    def __init__(self, assistant):
        self.a, self.failed = assistant, False
        self.found_at = 0  # когда искали в мессенджере
        self.grid_at = 0
        self.written_at = 0  # когда написали текст, который ждёт отправки
        self.app_at, self.app = 0, ""  # какой мессенджер открывали последним
        self.account = ""  # имя аккаунта: его Телеграм пишет в заголовке, когда чат не открыт
        self.background = False  # долгий поиск идёт отдельно, чтобы услышать «стоп»
        self.worker, self.cancel = None, threading.Event()

    def busy(self):
        return bool(self.worker and self.worker.is_alive())

    def stop(self):
        """Прекращает поиск. False, если он не закончился сразу."""
        self.cancel.set()
        if self.busy():
            self.worker.join(5)
        return not self.busy()

    def pause(self, seconds):
        if threading.current_thread() is not self.worker:
            time.sleep(seconds)
        elif self.cancel.wait(seconds):
            raise Stopped

    def run(self, action, value, app):
        def work():
            try:
                getattr(self, "do_" + action)(value, app)
            except Stopped:
                pass
            except Exception as error:  # окно могли закрыть во время работы
                print("Не получилось:", error)
                self.system.say("Не получилось это сделать в программе.")
            self.a.follow_until = time.time() + 45
        self.failed = False
        self.a.follow_until = time.time() + 45  # дальше можно говорить без имени
        if self.background and action in ("chat", "message", "call", "unread", "topic"):
            self.cancel.clear()
            self.worker = threading.Thread(target=work, daemon=True)
            self.worker.start()
        else:
            work()

    @property
    def system(self):
        return self.a.actions.system

    def window(self, app=""):
        """(окно, заголовок, программа): названная программа, иначе та, что сейчас перед глазами."""
        try:
            shown = self.system.windows()
            if app:
                own = [w for w in shown if app in w[2].lower()]
                named = [w for w in shown if app in w[1].lower() and w[2].lower() not in NOT_CHAT]  # папка «Telegram Desktop» не подходит
                return (own + named + [None])[0]
            hwnd = self.system.active()
        except Exception:
            return None
        return next((w for w in shown if w[0] == hwnd), None)

    def messenger(self, text=""):
        """Какой мессенджер имеется в виду: названный или открытый сейчас."""
        app = app_named(text)
        if app:
            return app
        window = self.window()
        if window:
            for name in MESSENGERS.values():
                if name in window[2].lower():
                    return name
            return ""
        return self.app if time.time() - self.app_at < 90 else ""

    def plan(self, said):
        """Что просят сделать: (действие, значение, программа) или None."""
        text = " ".join(re.sub(r"^(?:(?:теперь|потом|еще|а|ну|давай|там|здесь|тут|и) )+", "", said).split())
        if re.search(r"\bпапк", said):
            return None
        if self.a.last_folder and self.a.shown_at > self.found_at and any(items.MUSIC.match(w) for w in said.split()) and items.parse(said):
            return None  # «там найди десятую музыку»: это про открытую папку
        named = app_named(text)
        plain = " ".join(NAMED.sub(" ", text).split())
        if UNREAD.match(plain):
            return "unread", "", "telegram"
        call = CALL.match(plain)
        if call and named != "whatsapp":
            return "call", clean(call.group(1)), "telegram"
        topic = TOPIC.match(plain)
        if topic and (named or self.messenger()):
            return "topic", topic.group(1), "telegram"
        if re.match(r"^\S+ из ", text):
            return None  # «выйди из телеграма»
        number = row(" ".join(NAMED.sub(" ", text).split()))
        if number and (named or self.messenger()) and not (self.a.last_folder and self.a.shown_at > max(self.found_at, self.app_at) and not named):
            return "result", number, named or self.messenger()
        entered = ENTERING.match(text)
        if entered:  # «зайди в телеграм в группу новости» -> «открой группу новости»
            text = text[entered.end():]
            if not STARTS.match(text):
                text = "открой " + text
        rest = NAMED.sub(" ", text)
        rest = " ".join(re.sub(r"^\s*(?:там|и)\b", "", rest).split())
        if GRID.match(rest):
            return "grid", "", ""
        if SEND.match(rest):
            return "send", "", named
        scroll = SCROLL.match(rest)
        if scroll:
            return "scroll", scroll.group(1) or "вниз", ""
        both = AND_WRITE.match(rest)
        if both and (named or CHAT.match(both.group(1)) or self.messenger()) and not AWAY.search(both.group(1)):
            start = CHAT.match(both.group(1)) or FIND.match(both.group(1)) or OPEN.match(both.group(1))
            if start and clean(start.group(1)):
                return "message", (clean(start.group(1)), both.group(2)), named or self.messenger() or "telegram"
        to = WRITE_TO.match(rest)
        if to and (named or self.messenger()):
            return "message", (clean(to.group(1)), to.group(2)), named or self.messenger()
        press = PRESS.match(rest)
        if press:
            return "press", press.group(1) or "", named
        if rest in ("найди", "поиск", "ищи") and not named and self.messenger():
            return "find", "", self.messenger()
        find = FIND.match(rest)
        if find and not AWAY.search(rest):
            value = clean(find.group(1))
            opens = re.search(r" и (?:открой|зайди|нажми)(?: \w+)?$", value)
            if opens:
                value = value[:opens.start()]
            app = self.messenger(text)
            if app or HERE.search(said):
                return "chat" if opens and app else "find", value, app
        chat = CHAT.match(rest)
        if chat and not AWAY.search(rest):
            return "chat", clean(chat.group(1)), named or self.messenger() or "telegram"
        if named and OPEN.match(rest) and clean(OPEN.match(rest).group(1)):
            return "chat", clean(OPEN.match(rest).group(1)), named
        going = re.match(r"^(?:зайди|перейди)(?: в| на)? (.+)$", rest)
        if going and not AWAY.search(rest) and self.messenger():
            return "chat", clean(going.group(1)), self.messenger()
        write = WRITE.match(rest)
        if write:
            return "write", write.group(1), named
        if time.time() - self.found_at < 120 and self.found_at > self.a.shown_at:
            asked = items.parse(rest)
            if asked and not asked[2] and not any(items.MUSIC.match(w) for w in rest.split()):
                return "result", asked[0], self.messenger()
        if self.showing() and as_number(rest):
            return "press", rest, ""
        return None

    def sure(self, said):
        """Для фраз без имени: отправляем и пишем, только если это явно продолжение."""
        plan = self.plan(said)
        if not plan:
            return False
        if plan[0] == "call":
            return False  # звонить только по имени помощника
        sends = plan[0] == "send" or plan[0] == "message" or plan[:2] in (("press", "энтер"), ("press", "ввод"))
        return time.time() - self.written_at < 60 and plan[0] == "send" if sends else True

    def showing(self):
        return time.time() - self.grid_at < 90

    def handle(self, said):
        plan = self.plan(said)
        if not plan:
            return False
        action, value, app = plan
        self.run(action, value, app)
        return True

    def get(self, app):
        """Выводит программу вперёд, а если она закрыта, открывает её."""
        window = self.window(app)
        if not window and app:
            name = [k for k, v in MESSENGERS.items() if v == app][0]
            if not self.a.launch(name):
                self.system.say("Не нашёл программу " + name)
                return None
            until = time.time() + 20
            while not window and time.time() < until:
                self.pause(0.5)
                window = self.window(app)
            self.pause(1.5)
        if not window:
            self.system.say("Сначала откройте нужное окно.")
            return None
        if not self.system.front(window[0]):
            self.system.say("Не могу переключиться на это окно. Щёлкните по нему мышкой и повторите.")
            return None
        if app:
            self.app, self.app_at = app, time.time()
        return window

    def search(self, value, app):
        window = self.get(app)
        if not window:
            return None
        if app:  # Esc закрывает открытый чат, иначе поиск пойдёт внутри него
            self.close_chat(app)
            if not self.system.front(window[0]):
                return None
        self.system.press([0x11, 0x46])
        self.pause(0.4)
        self.system.press([0x11, 0x41])
        if value:
            self.system.type_text(value)
        return window

    def do_find(self, value, app):
        window = None if app else self.window()
        exe = window[2].lower() if window else ""
        if value and any(b in exe for b in ("chrome", "msedge", "firefox", "opera", "browser", "yandex")):
            tube = "youtube" in window[1].lower()
            self.system.open(("https://www.youtube.com/results?search_query=" if tube else "https://www.google.com/search?q=")
                             + urllib.parse.quote(value))
            self.system.say("Ищу " + value)
            return
        window = self.search(names.variants(value, translit)[0] if app and value else value, app)
        if not window:
            return
        if app:
            self.found_at = time.time()
            self.system.say("Нашёл, что есть. Скажите: открой первый, или второй." if value else "Что искать? Скажите: найди, и название.")
        else:
            self.system.press([ENTER])
            self.system.say("Ищу " + value)

    def do_chat(self, value, app):
        name, _ = self.enter(value, app)
        self.failed = not name
        if name:
            self.system.say("Открыл чат " + name)

    def do_call(self, value, app):
        """Открывает чат человека и переспрашивает: сам без «да» не звонит."""
        name, _ = self.enter(value, app)
        self.failed = not name
        if name:
            self.a.ask("Позвонить: %s? Скажите да или нет." % name, self.dial)

    def dial(self):
        if not self.get("telegram"):
            return
        self.pause(0.3)
        spot = next((b for b in self.system.buttons() if b[2].strip().lower() in CALL_BUTTON), None)
        if spot:
            self.system.click(spot[0], spot[1], pixels=True)
            self.system.say("Звоню.")
        elif self.system.grid(COLUMNS, ROWS):
            self.grid_at = time.time()
            self.system.say("Кнопку звонка не вижу. Это может быть группа. Назовите число, на котором трубка.")
        else:
            self.system.say("Кнопку звонка не вижу.")

    def topics(self):
        return [(x, y, TOPIC_ROW.match(n).group(1)) for x, y, n in self.system.buttons() if TOPIC_ROW.match(n)]

    def do_topic(self, value, app):
        """Тема внутри группы, которая сейчас открыта."""
        if not self.get(app):
            self.failed = True
            return
        found = self.topics()
        spot = best_button(value, found) or next((t for t in found if names.compare(value, t[2], translit)), None)
        self.failed = not spot
        if spot:
            self.system.click(spot[0], spot[1], pixels=True)
            self.pause(0.6)
            self.system.say("Открыл тему " + spot[2])
        elif found:
            print("Темы:", ", ".join(t[2] for t in found))
            self.system.say("Такой темы не вижу. Есть: %s." % ", ".join(t[2] for t in found[:6]))
        else:
            self.system.say("Тем не вижу. Сначала откройте группу. Если темы на экране, скажите: покажи сетку.")

    def do_unread(self, _value, app):
        """Читает вслух, кто и что написал. Чаты при этом не открывает, сообщения остаются непрочитанными."""
        if not self.get(app):
            return
        self.close_chat(app)
        self.pause(0.5)
        rows = [r for r in (unread_row(n) for _, _, n in self.system.buttons()) if r]
        if rows:
            for name, count, text in rows:
                print("  %s (%d): %s" % (name, count, text))
            say = ["%s, новых %d%s" % (name, count, ": " + text[:200] if text else "") for name, count, text in rows[:5]]
            self.system.say(". ".join(say) + (". И ещё чатов: %d" % (len(rows) - 5) if len(rows) > 5 else ""))
            return
        window = self.window(app)
        total = re.search(r"\((\d+)\)", HIDDEN.sub("", window[1])) if window else None
        self.system.say("Непрочитанных: %s. Прочитать их вслух не смог, обновите Телеграм до новой версии." % total.group(1) if total
                        else "Новых сообщений не вижу.")

    def chat_title(self, app):
        """Название открытого сейчас чата из заголовка окна. Пусто, если чат не открыт."""
        window = self.window(app)
        title = HIDDEN.sub("", window[1]) if window else ""  # Телеграм окружает название невидимыми знаками
        title = re.sub(r"^\(\d+\) ", "", title.strip())
        title = re.sub(r"\s*[–—-]?\s*\(\d+\)$", "", title).strip()
        title = re.sub(r"\s+[–—-]\s+(?:telegram|whatsapp).*$", "", title, flags=re.I)
        if " @ " in title:  # в Телеграме несколько аккаунтов: «чат @ аккаунт»
            title = title.rsplit(" @ ", 1)[0].strip()
        elif title == self.account:
            return ""
        return "" if title.lower() in ("telegram", "whatsapp", "telegram desktop") else title

    def close_chat(self, app):
        """Закрывает открытый чат, иначе поиск пойдёт внутри него."""
        self.account = ""
        for step in range(4):
            self.system.press([ESC])
            self.pause(0.25)
            if step and not self.chat_title(app):
                return
        window = self.window(app)
        if app == "telegram" and window and " @ " not in window[1]:
            self.account = self.chat_title(app)  # чатов уже нет, значит это имя аккаунта

    def open_link(self, item):
        """Открывает чат по запомненной ссылке, без поиска. None: ссылка не сработала."""
        if not self.get("telegram"):
            raise Stopped
        self.close_chat("telegram")
        if not self.a.open_with([item["to"]]):
            return None
        for _ in range(12):
            self.pause(0.5)
            title = self.chat_title("telegram")
            if title:
                return title
        return ""

    def enter(self, value, app):
        """Открывает чат и проверяет заголовок окна. Возвращает (название, совпало ли целиком)."""
        value = re.sub(r"^(?:чат|канал|группу|группа|диалог|переписку|бота) ", "", value)
        if not self.system.online():
            self.system.say("Сейчас нет интернета. Включите его и повторите.")
            return None, False
        key = self.a.saved.find(value) if app == "telegram" else None
        item = self.a.saved.items[key] if key else None
        exact_title = item["to"] if item and item["kind"] == "chat" else ""
        self.system.say("Открываю " + key if key else "Ищу чат.")
        if item and item["to"].startswith("tg:"):
            title = self.open_link(item)
            if title:
                known = item.get("title") == title
                if not known:
                    item["title"] = title
                    self.a.saved.write()
                self.a.saved.saw(title)
                return title, known
            if title == "":
                self.a.actions.problem = "Ссылку открыл, но название чата в заголовке окна не увидел."
                self.system.say("Ссылку открыл, но названия чата не вижу. Посмотрите, открылся ли он.")
                return None, False
            name = re.search(r"domain=(\w+)", item["to"])
            if name:
                exact_title = "@" + name.group(1)
        if not self.get(app):
            return None, False
        tries = names.variants(value, translit)[:5]
        if exact_title:
            tries = [exact_title]
        else:  # такой чат уже открывали: сначала ищем по точному названию
            tries = [t for t in self.a.saved.chats if names.compare(value, t, translit)][:2] + tries
        for query in tries:
            print("Ищу чат:", query)
            if not self.search(query, app):
                return None, False
            self.pause(1.6)  # Телеграм ищет и в интернете
            self.system.press([ENTER])
            self.pause(0.8)
            title, strange = self.chat_title(app), False
            if app == "whatsapp":  # в его заголовке названия чата нет, проверить нельзя
                self.system.say("Открыл в Ватсапе первое, что нашёл. Проверьте, тот ли это чат. Потом скажите: напиши, и текст.")
                return None, False
            if not title and app == "telegram" and query == tries[0]:
                shown = self.topics()
                if shown:  # открылась группа, разделённая на темы: заголовка у неё нет, пока не выбрана тема
                    print("Темы:", ", ".join(t[2] for t in shown))
                    self.found_at = 0
                    self.system.say("Это группа с темами. Скажите: открой тему, и название. Есть: %s." % ", ".join(t[2] for t in shown[:6]))
                    return None, False
            if not title:  # среди своих чатов нет: пробуем первую строку общего поиска Телеграма
                self.system.press([DOWN])
                self.pause(0.1)
                self.system.press([ENTER])
                self.pause(1.0)
                title, strange = self.chat_title(app), True
            if exact_title:
                same = 2 if title == exact_title else 1 if title and exact_title[0] == "@" else names.compare(value, title, translit)
            else:
                same = names.compare(value, title, translit)
            if title and same:
                if not strange:
                    self.a.saved.saw(title)
                return title, same == 2 and not strange  # в чужой чат сам не отправит
        self.search(tries[0], app)
        self.found_at = time.time()
        self.a.actions.problem = "Чат с названием «%s» не открылся. Я искал: %s." % (value, ", ".join(tries))
        self.system.say("Чат %s сам не нашёл. Посмотрите список слева. Если он там, скажите: открой первый, или второй." % value)
        return None, False

    def do_message(self, value, app):
        """«Зайди в группу ... и напиши ...»: пишет сам, а отправляет после слова «отправь»."""
        chat, text = value
        now = re.search(r" и (?:отправь|отправить)$", text)
        if now:
            text = text[:now.start()]
        name, exact = self.enter(chat, app)
        self.failed = not name
        if not name:
            return  # не тот чат: ничего не пишем
        self.pause(0.1)  # последняя возможность сказать «стоп»
        self.system.type_text(text[:1].upper() + text[1:])
        self.written_at = time.time()
        self.pause(0.1)
        if now and exact:
            self.written_at = 0
            self.system.press([ENTER])
            self.system.say("Отправил в чат %s: %s" % (name, text))
        else:
            self.system.say("Написал в чат %s: %s. Чтобы отправить, скажите: отправь." % (name, text))

    def do_result(self, number, app):
        if self.get(app):
            if app == "telegram" and time.time() - self.found_at > 120:  # поиска не было: считаем строки в списке чатов
                self.close_chat(app)
                self.system.press([0x11, 0x12, 0x24])  # Ctrl+Alt+Home: первый чат
                for _ in range(max(number, 1) - 1):
                    self.pause(0.15)
                    self.system.press([0x12, DOWN])  # Alt+вниз: следующий чат
            else:
                for _ in range(max(number, 1)):  # первое нажатие вниз выбирает первую строку
                    self.system.press([DOWN])
                    self.pause(0.1)
                self.system.press([ENTER])
            self.pause(0.8)
            title = self.chat_title(app) if app else ""
            if app == "telegram" and not title:
                self.system.say("Не открылось. Скажите: покажи сетку, и назовите число, куда нажать.")
                return
            self.found_at = 0
            self.a.saved.saw(title)
            self.system.say("Открыл чат " + title if title else "Открываю.")

    def do_write(self, value, app):
        if self.get(app):
            self.system.type_text(value[:1].upper() + value[1:])
            self.written_at = time.time()
            self.system.say("Написал: %s. Чтобы отправить, скажите: отправь." % value)

    def do_send(self, _value, app):
        app = app or self.messenger()
        if not app:
            self.system.say("Отправить могу только в Телеграме или Ватсапе. Сначала откройте чат.")
        elif self.get(app):
            self.system.press([ENTER])
            self.written_at = 0
            self.system.say("Отправил.")

    def do_scroll(self, value, _app):
        if self.get(""):
            self.system.press([0x21 if value == "вверх" else 0x22])

    def do_grid(self, _value, _app):
        if self.system.grid(COLUMNS, ROWS):
            self.grid_at = time.time()
            self.system.say("Назовите число, куда нажать.")
        else:
            self.system.say("Сетка не открылась.")

    def do_press(self, value, app):
        value = re.sub(r"^(?:на|по|кнопку|кнопка) ", "", value)
        times = 1
        many = re.match(r"^(.+?) (раз|раза)$", value)
        if many:
            words = many.group(1).split()
            for i in range(len(words)):
                count, end = extras.number(words, i)
                if count and end == len(words):
                    times, value = min(count, 30), " ".join(words[:i])
                    break
        number = as_number(value) if value else 0
        if number and self.showing():
            self.grid_at = 0
            self.system.grid(0, 0)
            if number > COLUMNS * ROWS:
                self.system.say("Такого числа на сетке нет.")
                return
            row, column = divmod(number - 1, COLUMNS)
            self.system.click((column + 0.5) / COLUMNS, (row + 0.5) / ROWS)
            self.system.say("Нажал.")
            return
        if number and time.time() - self.found_at < 60:
            return self.do_result(number, app or self.messenger())
        key = KEYS.get(value) or KEYS.get((difflib.get_close_matches(value, KEYS, 1, 0.85) or [""])[0])
        if key:
            if self.get(app):
                for _ in range(times):
                    self.system.press(key)
                    self.pause(0.05)
            return
        if not value or number:
            return self.do_grid("", "")
        window = self.get(app)
        if not window:
            return
        if value.startswith("поиск") and self.messenger():
            return self.do_find("", self.messenger())
        if value.startswith("отправ"):
            return self.do_send("", app)
        spot = best_button(value, self.system.buttons())
        if spot:
            print("Нажимаю:", spot[2])
            self.system.click(spot[0], spot[1], pixels=True)
            self.system.say("Нажал.")
            return
        if self.system.grid(COLUMNS, ROWS):
            self.grid_at = time.time()
            self.system.say("Такую кнопку не нашёл. Назовите число с экрана, куда нажать.")
        else:
            self.system.say("Такую кнопку не нашёл.")


def unread_row(label):
    """Строка списка чатов, как её отдаёт Телеграм: «Группа, Работа, 3 новых сообщения, Привет, Получено 12:30»."""
    parts = [p.strip() for p in HIDDEN.sub("", KIND.sub("", label)).split(", ")]
    for i, part in enumerate(parts):
        count = COUNT.match(part)
        if count and i:
            name = [p for p in parts[:i] if not SERVICE.match(p)]
            text = [p for p in parts[i + 1:] if p and not SERVICE.match(p)]
            return ", ".join(name) or parts[0], int(count.group(1)), ", ".join(text)
    return None


def best_button(value, buttons):
    """Кнопка, подпись которой больше всего похожа на сказанное."""
    from places import norm, same_word, spoken
    best, found = 0.0, None
    words = [w for w in value.split() if len(w) > 1] or [value]
    for spot in buttons:
        parts = norm(spot[2]).split()[:12]
        if not parts:
            continue
        near = [max(max(same_word(w, p), same_word(translit(w), spoken(p))) for p in parts) for w in words]
        if min(near) < 0.75:
            continue
        rating = sum(near) / len(near) - 0.02 * max(0, len(parts) - len(words))
        if rating > best:
            best, found = rating, spot
    return found


def translit(text):
    from azamat import translit as convert
    return convert(text)
