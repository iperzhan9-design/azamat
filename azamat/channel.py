# -*- coding: utf-8 -*-
"""Ваш YouTube-канал и проверка интернета. Без ключей и без оплаты."""
import re
import socket
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/"}


def online():
    for host in ("www.youtube.com", "www.google.com"):
        try:
            socket.create_connection((host, 443), 3).close()
            return True
        except OSError:
            continue
    return False


def watch(say, back=None):
    """Говорит, когда интернет появляется или пропадает."""
    def loop():
        before = online()
        while True:
            time.sleep(20)
            now = online()
            if now != before:
                say("Интернет появился." if now else "Интернет пропал.")
                before = now
                if now and back:
                    back()
    threading.Thread(target=loop, daemon=True).start()


def url_of(channel):
    channel = channel.strip()
    if channel.startswith("https://"):
        return channel
    return "https://www.youtube.com/@" + channel.lstrip("@")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cookie": "CONSENT=YES+1"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8", "replace")


def first_video(query, get=None):
    """Адрес первого ролика из поиска YouTube или None."""
    try:
        page = (get or fetch)("https://www.youtube.com/results?search_query=" + urllib.parse.quote(query))
    except (OSError, ValueError):
        return None
    found = re.search(r'"videoRenderer":\{"videoId":"([\w-]{11})"', page) or re.search(r'"videoId":"([\w-]{11})"', page)
    return "https://www.youtube.com/watch?v=" + found.group(1) if found else None


def channel_id(page):
    found = re.search(r'(?:"externalId":"|channel_id=|/channel/)(UC[\w-]{22})', page)
    return found.group(1) if found else None


def summary(feed, count=3):
    root = ET.fromstring(feed)
    videos = []
    for entry in root.findall("a:entry", NS)[:count]:
        stats = entry.find(".//m:statistics", NS)
        views = stats.get("views", "0") if stats is not None else "0"
        videos.append("%s. Просмотров: %s" % (entry.findtext("a:title", "", NS), views))
    return "Последние ролики. " + ". ".join(videos) if videos else "На канале не нашёл роликов."


def report_one(address, get=fetch):
    try:
        ident = channel_id(url_of(address)) or channel_id(get(url_of(address)))
        if not ident:
            return "Не нашёл канал. Проверьте адрес в настройках."
        return summary(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + ident))
    except (OSError, ET.ParseError):
        return "Не получилось проверить. Проверьте интернет и адрес."


def report(chosen, say, get=fetch):
    """chosen: список (имя, адрес). Говорит всё одним сообщением, чтобы голоса не накладывались."""
    count = 3 if len(chosen) == 1 else 1
    parts = []
    for name, address in chosen:
        text = report_one(address, get)
        if count == 1:
            text = text.replace("Последние ролики. ", "Последний ролик. ").split(". ")
            text = ". ".join(text[:3])
        parts.append("Канал %s. %s" % (name, text))
    say(". ".join(parts))


ORDINALS = ("первый", "второй", "третий", "четвертый", "пятый", "шестой")
CHECK = ("проверь", "проверить")
OPEN = ("открой", "открыть", "зайди", "зайти")


def pick(words, channels):
    """Какие каналы имели в виду. channels: список (имя, адрес) только с заполненными адресами или без."""
    text = " ".join(words)
    for name, address in channels:
        if name.lower().replace("ё", "е") in text:
            return [(name, address)]
    for i, word in enumerate(ORDINALS[:len(channels)]):
        if word in words:
            return [channels[i]]
    return channels


def handle(command, channels, say, open_url):
    words = command.split()
    if not words or words[0] not in CHECK + OPEN or not any(w.startswith("канал") for w in words):
        return False
    chosen = [(n, a) for n, a in pick(words[1:], list(channels.items())) if a.strip()]
    if not chosen:
        say("Сначала впишите адрес этого канала в файл настроек.")
    elif not online():
        say("Нет интернета. Включите его и повторите.")
    elif words[0] in CHECK:
        say("Проверяю.")
        threading.Thread(target=report, args=(chosen, say), daemon=True).start()
    else:
        for _, address in chosen:
            open_url(url_of(address))
    return True
