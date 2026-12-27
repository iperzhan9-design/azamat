"""Работа внутри открытой программы: искать, открыть чат, написать текст, нажать кнопку."""
import difflib
import re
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
        self.a = assistant
        self.found_at = 0  # когда искали в мессенджере
        self.grid_at = 0
        self.written_at = 0  # когда написали текст, который ждёт отправки
        self.app_at, self.app = 0, ""  # какой мессенджер открывали последним

    @property
    def system(self):
        return self.a.actions.system

    def window(self, app=""):
        """(окно, заголовок, программа): названная программа, иначе та, что сейчас перед глазами."""
        try:
            shown = self.system.windows()
            if app:
                return next((w for w in shown if app in w[2].lower() or app in w[1].lower() and "chrome" not in w[2].lower()), None)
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
        if time.time() - self.found_at < 60 and self.found_at > self.a.shown_at:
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
        sends = plan[0] == "send" or plan[0] == "message" or plan[:2] in (("press", "энтер"), ("press", "ввод"))
        return time.time() - self.written_at < 60 and plan[0] == "send" if sends else True

    def showing(self):
        return time.time() - self.grid_at < 90

    def handle(self, said):
        plan = self.plan(said)
        if not plan:
            return False
        action, value, app = plan
        self.a.follow_until = time.time() + 45  # дальше можно говорить без имени
        try:
            getattr(self, "do_" + action)(value, app)
        except Exception as error:  # окно могли закрыть во время работы
            print("Не получилось:", error)
            self.system.say("Не получилось это сделать в программе.")
        self.a.follow_until = time.time() + 45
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
                time.sleep(0.5)
                window = self.window(app)
            time.sleep(1.5)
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
            for _ in range(2):
                self.system.press([ESC])
                time.sleep(0.25)
            if not self.system.front(window[0]):
                return None
        self.system.press([0x11, 0x46])
        time.sleep(0.4)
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
        if name:
            self.system.say("Открыл чат " + name)

    def chat_title(self, app):
        """Название открытого сейчас чата из заголовка окна."""
        window = self.window(app)
        title = re.sub(r"^\(\d+\) |\s*[–—-]?\s*\(\d+\)$", "", window[1]).strip() if window else ""
        title = re.sub(r"\s+[–—-]\s+(?:telegram|whatsapp).*$", "", title, flags=re.I)
        return "" if title.lower() in ("telegram", "whatsapp", "telegram desktop") else title

    def enter(self, value, app):
        """Ищет чат разными написаниями и проверяет заголовок окна. Возвращает (название, совпало ли целиком)."""
        value = re.sub(r"^(?:чат|канал|группу|группа|диалог|переписку|бота) ", "", value)
        if not self.get(app):
            return None, False
        tries = names.variants(value, translit)
        self.system.say("Ищу чат.")
        for query in tries:
            print("Ищу чат:", query)
            if not self.search(query, app):
                return None, False
            time.sleep(1.8)  # Телеграм ищет и в интернете
            self.system.press([ENTER])
            time.sleep(0.8)
            title = self.chat_title(app)
            same = names.compare(value, title, translit)
            if same:
                return title, same == 2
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
        if not name:
            return  # не тот чат: ничего не пишем
        self.system.type_text(text[:1].upper() + text[1:])
        self.written_at = time.time()
        if now and exact:
            self.written_at = 0
            self.system.press([ENTER])
            self.system.say("Отправил в чат %s: %s" % (name, text))
        else:
            self.system.say("Написал в чат %s: %s. Чтобы отправить, скажите: отправь." % (name, text))

    def do_result(self, number, app):
        if self.get(app):
            for _ in range(max(number, 1) - 1):
                self.system.press([DOWN])
                time.sleep(0.1)
            self.system.press([ENTER])
            time.sleep(0.8)
            title = self.chat_title(app) if app else ""
            if app and not title:
                self.system.say("Не открылось. Скажите: покажи сетку, и назовите число, куда нажать.")
                return
            self.found_at = 0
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
                    time.sleep(0.05)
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
