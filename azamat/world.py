# -*- coding: utf-8 -*-
"""Погода, новости и перевод. Нужен интернет, ключи и оплата не нужны."""
import json
import re
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import learn

WEATHER = re.compile(r"^(?:(?:скажи|покажи|расскажи|подскажи|какая|какой|какие|там|сейчас|сегодня|будет) )*(?:погода|погоду|прогноз погоды)"
                     r"(?: (?:сейчас|сегодня|будет|на))*( завтра)?(?: (?:в|во) (?:городе )?(.+?))?( завтра)?$")
CITY = re.compile(r"^(?:мой город(?: это)?|я живу в(?: городе)?|запомни (?:мой )?город) (.+)$")
NEWS = re.compile(r"^(?:(?:скажи|расскажи|прочитай|покажи|какие|последние|свежие|есть|что|главные|сегодня|мне) )*новости"
                  r"(?: (?:на )?(?:сегодня|сейчас))?(?: (?:про |о |об |на тему )?(.+))?$")
TRANSLATE = re.compile(r"^(?:переведи|перевести|переводи|как будет)(?: мне)?(?: (?:слово|фразу|текст))?"
                       r"(?: (?:на|по) (английск\w+|русск\w+|казахск\w+|немецк\w+|турецк\w+|китайск\w+))?(?: (?:слово|фразу|текст))? (.+?)"
                       r"(?: (?:на|по) (английск\w+|русск\w+|казахск\w+|немецк\w+|турецк\w+|китайск\w+))?$")
LANGUAGES = {"англ": "en", "русс": "ru", "каза": "kk", "неме": "de", "туре": "tr", "кита": "zh-CN"}
SKY = {0: "ясно", 1: "почти ясно", 2: "переменная облачность", 3: "пасмурно", 45: "туман", 48: "туман с изморозью"}


def sky(code):
    if code in SKY:
        return SKY[code]
    for low, high, name in ((51, 57, "морось"), (61, 67, "дождь"), (71, 77, "снег"), (80, 82, "ливень"), (85, 86, "снегопад"), (95, 99, "гроза")):
        if low <= code <= high:
            return name
    return "облачно"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def degrees(value):
    value = int(round(value))
    return "минус %d" % -value if value < 0 else str(value)


def spellings(city):
    """«астане» -> астане, астана, астан, астань: город называют в разных падежах."""
    found = [city]
    if city[-1] in "еиуы":
        found += [city[:-1] + "а", city[:-1], city[:-1] + "ь", city[:-1] + "й"]
    return found


def place(city, fetch=get):
    for name in spellings(city):
        page = json.loads(fetch("https://geocoding-api.open-meteo.com/v1/search?count=5&language=ru&name=" + urllib.parse.quote(name)))
        results = page.get("results") or []
        if results:
            return max(results, key=lambda r: r.get("population") or 0)
    return None


def weather(city, tomorrow=False, fetch=get):
    spot = place(city, fetch)
    if not spot:
        return "Не нашёл город " + city
    page = json.loads(fetch("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,weather_code,wind_speed_10m"
                            "&daily=temperature_2m_max,temperature_2m_min,weather_code&wind_speed_unit=ms&timezone=auto&forecast_days=2"
                            % (spot["latitude"], spot["longitude"])))
    day, i = page["daily"], 1 if tomorrow else 0
    span = "от %s до %s градусов" % (degrees(day["temperature_2m_min"][i]), degrees(day["temperature_2m_max"][i]))
    if tomorrow:
        return "%s. Завтра %s, %s." % (spot["name"], span, sky(day["weather_code"][1]))
    now = page["current"]
    return "%s. Сейчас %s, %s, ветер %d метров в секунду. За день %s." % (
        spot["name"], degrees(now["temperature_2m"]), sky(now["weather_code"]), round(now["wind_speed_10m"]), span)


def news(about="", fetch=get, count=5):
    query = "/search?q=%s&" % urllib.parse.quote(about) if about else "?"
    root = ET.fromstring(fetch("https://news.google.com/rss" + query + "hl=ru&gl=KZ&ceid=KZ:ru").encode("utf-8"))
    titles = [re.sub(r"\s+-\s+[^-]+$", "", item.findtext("title", "")).strip() for item in root.iter("item")]
    return [t for t in titles if t][:count]


def language(word):
    return LANGUAGES.get((word or "")[:4], "")


def translate(text, to="en", fetch=get):
    source = "en" if re.search(r"[a-z]", text) and not re.search(r"[а-я]", text) else "ru"
    if source == to:
        to = "ru" if source == "en" else "en"
    page = json.loads(fetch("https://api.mymemory.translated.net/get?q=%s&langpair=%s|%s" % (urllib.parse.quote(text), source, to)))
    if str(page.get("responseStatus")) != "200":
        raise ValueError(page.get("responseDetails"))
    return page["responseData"]["translatedText"]


class World:
    def __init__(self, assistant, config):
        self.a, self.city = assistant, config.get("city", "")

    def mine(self, command):
        return bool(WEATHER.match(command) or CITY.match(command) or NEWS.match(command) or TRANSLATE.match(command))

    def later(self, make):
        """Скачивает в фоне, чтобы не переставать слушать."""
        say = self.a.actions.system.say
        if not self.a.actions.system.online():
            self.a.actions.problem = "Для этого нужен интернет."
            say("Для этого нужен интернет. Включите его и повторите.")
            return

        def work():
            try:
                say(make())
            except (OSError, ValueError, KeyError, IndexError, TypeError, ET.ParseError) as error:
                print("Сайт не ответил:", repr(error)[:200])
                say("Сайт сейчас не отвечает. Попробуйте позже.")
        threading.Thread(target=work, daemon=True).start()

    def handle(self, command):
        say = self.a.actions.system.say
        city = CITY.match(command)
        if city:
            self.city = city.group(1)
            learn.update(lambda config: config.update(city=self.city))
            say("Запомнил ваш город. Теперь спрашивайте: какая погода.")
            return True
        found = WEATHER.match(command)
        if found:
            name = found.group(2) or self.city
            if not name:
                say("Скажите ваш город, например: мой город Астана.")
            else:
                self.later(lambda: weather(name, bool(found.group(1) or found.group(3))))
            return True
        found = NEWS.match(command)
        if found:
            def read():
                titles = news(found.group(1) or "")
                for title in titles:
                    print(" -", title)
                return ". ".join(titles) if titles else "Новостей не нашёл."
            self.later(read)
            return True
        found = TRANSLATE.match(command)
        if found:
            to = language(found.group(1) or found.group(3)) or "en"
            self.later(lambda: translate(found.group(2), to))
            return True
        return False
