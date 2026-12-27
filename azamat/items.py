"""Файлы открытой папки по номеру: «поставь пятую музыку», «открой третий файл», «открой последнюю папку»."""
import os
import re
import struct
import subprocess

import extras
import places

ORDER = {}
for _i, _w in enumerate("перв втор трет четверт пят шест седьм восьм девят десят одиннадцат двенадцат тринадцат четырнадцат "
                        "пятнадцат шестнадцат семнадцат восемнадцат девятнадцат двадцат".split(), 1):
    ORDER[_w] = _i
ORDER.update({"тридцат": 30, "сороков": 40, "пятидесят": 50, "шестидесят": 60, "семидесят": 70, "восьмидесят": 80,
              "девяност": 90, "сот": 100})
TENS = {"двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60, "семьдесят": 70,
        "восемьдесят": 80, "девяносто": 90, "сто": 100}
ENDING = re.compile(r"(?:ую|ой|ый|ий|ью|ое|ье|ая|ья|ые|ого|его|ем|ом)$")
MUSIC = re.compile(r"^(?:музык|песн|трек|мелоди|клип|видео|ролик|аудио)")
THING = re.compile(r"^(?:файл|строч|строк|раздел|пункт|элемент|папк|документ|фот|картин|проект|номер|штук|позици|запис|ярлык|верси)")
VERB = re.compile(r"^(?:откр|включ|постав|запуст|найд|найт|зайд|сыгр|воспроизвед|вруб|играй)")
PLAY = re.compile(r"^(?:включ|постав|сыгр|воспроизвед|вруб|играй)")
WITH = set("который которую которая которое ты я он она они открыл открыла открыли открытой открыта сам сама ну давай там-то "
           "внутри списке список счету порядку под этим этих этому том той их самую самый прямо сейчас то вот же "
           "стоит лежит находится у нас что".split())


def ordinal(word):
    stem = ENDING.sub("", word)
    return ORDER.get(stem, 0) if stem != word else 0


def parse(text):
    """(номер, музыка ли, лишние слова) или None. Номер -1 значит последний."""
    words = text.split()
    here = re.search(r"\bэт\w+ (?:папк\w*|\w+ есть)\b", text) and not re.search(r"\b(?:закр|что|сколько|какая|какие)", text)
    if not here and not any(VERB.match(w) for w in words) or re.search(r"\b(?:ю ?т[ую]б|когда|таймер|громкост|звук)", text):
        return None
    number, used = 0, set()
    for i, word in enumerate(words):
        value = ordinal(word)
        if value:
            number = value
            used.add(i)
            j = i - 1
            while j >= 0 and words[j] in TENS and TENS[words[j]] > number % 100:  # «сто двадцать пятую»
                number += TENS[words[j]]
                used.add(j)
                j -= 1
            break
        if word.startswith("последн"):
            number, used = -1, {i}
            break
    if not number:  # «песню номер пять», «двадцать песню»
        for i in range(len(words)):
            value, j = extras.number(words, i)
            if value and (i and THING.match(words[i - 1]) and words[i - 1].startswith("номер")
                          or i and MUSIC.match(words[i - 1]) or j < len(words) and MUSIC.match(words[j])
                          or i and words[i - 1].startswith(("файл", "строк", "строч", "раздел", "пункт", "элемент", "позици", "запис"))
                          or here and j == len(words)):
                number, used = value, set(range(i, j))
                break
    if not number:
        return None
    rest = [w for i, w in enumerate(words) if i not in used and not VERB.match(w) and not MUSIC.match(w)
            and not THING.match(w) and w not in places.NOISE and w not in WITH]
    return number, any(MUSIC.match(w) for w in words) or any(PLAY.match(w) for w in words), rest


def shown(path, descending=False):
    """Всё, что видно в папке, в том же порядке: сначала папки, потом файлы."""
    folders, files = [], []
    try:
        for item in os.scandir(path):
            if item.name.lower() == "desktop.ini" or item.name.startswith(("~$", ".")):
                continue
            try:
                if getattr(item.stat(follow_symlinks=False), "st_file_attributes", 0) & 2:
                    continue  # скрытый
                (folders if item.is_dir() else files).append(item.path)
            except OSError:
                files.append(item.path)
    except OSError:
        return []
    return folders, files


def key_for(sort):
    name = lambda p: places.natural(os.path.basename(p))
    if "DateModified" in sort:
        return lambda p: (os.path.getmtime(p), name(p))
    if "DateCreated" in sort:
        return lambda p: (os.path.getctime(p), name(p))
    if "System.Size" in sort:
        return lambda p: (os.path.getsize(p), name(p))
    if "ItemType" in sort:
        return lambda p: (os.path.splitext(p)[1].lower(), name(p))
    return name


def rows(path, sort=""):
    """Строки папки так, как их показывает Проводник."""
    found = shown(path)
    if not found:
        return []
    down = "prop:-" in sort
    out = []
    for part in found:
        try:
            out.append(sorted(part, key=key_for(sort), reverse=down))
        except OSError:
            out.append(sorted(part, key=key_for("")))
    return out[1] + out[0] if down and "Name" in sort else out[0] + out[1]


def is_media(path):
    """Песня или видео. Ярлык на песню тоже считается."""
    name = path.lower()
    if name.endswith(".lnk"):
        name = name[:-4]
        if not name.endswith(places.MEDIA):
            name = target(path).lower()
    return name.endswith(places.MEDIA)


def target(path):
    """Куда ведёт ярлык. Читаем сам файл: это быстро и работает с русскими названиями."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        flags = struct.unpack_from("<I", data, 20)[0]
        at = 76
        if flags & 1:
            at += 2 + struct.unpack_from("<H", data, at)[0]
        if not flags & 2:
            return ""
        size, header, kind, _, local, _, suffix = struct.unpack_from("<7I", data, at)
        if not kind & 1:
            return ""
        if header >= 0x24:
            start = at + struct.unpack_from("<I", data, at + 28)[0]
            tail = at + struct.unpack_from("<I", data, at + 32)[0]
            return wide(data, start) + wide(data, tail)
        text = data[at + local:data.index(b"\0", at + local)] + data[at + suffix:data.index(b"\0", at + suffix)]
        return text.decode("mbcs" if os.name == "nt" else "cp1251", "replace")
    except (OSError, struct.error, ValueError):
        return ""


def wide(data, start):
    end = start
    while data[end:end + 2] not in (b"\0\0", b""):
        end += 2
    return data[start:end].decode("utf-16-le", "replace")


VIEWS = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
         "(New-Object -ComObject Shell.Application).Windows() | ForEach-Object { try { "
         "'{0}|{1}|{2}' -f $_.HWND, $_.Document.SortColumns, $_.Document.Folder.Self.Path } catch { } }")


def views():
    """Открытые окна Проводника: {окно: (папка, сортировка)}."""
    if os.name != "nt":
        return {}
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", VIEWS], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=12, creationflags=0x08000000).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    return parse_views(out.decode("utf-8", "replace"))


def parse_views(text):
    found = {}
    for line in text.lstrip("\ufeff").splitlines():
        part = line.strip().split("|", 2)
        if len(part) == 3 and part[0].isdigit() and part[2]:
            found[int(part[0])] = (part[2], part[1])
    return found
