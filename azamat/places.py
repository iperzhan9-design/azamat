# -*- coding: utf-8 -*-
"""Папки, файлы с рабочего стола и игры Steam, чтобы открывать их по названию."""
import difflib
import os
import re
import time

import extras

SKIP = {"windows", "program files", "program files (x86)", "programdata", "$recycle.bin", "appdata", "node_modules",
        "system volume information", "recovery", "perflogs", "venv", "__pycache__", "temp", "msocache"}


def norm(text):
    return " ".join("".join(c if c.isalnum() else " " for c in text.lower().replace("ё", "е")).split())


def walk(top, depth, found):
    try:
        items = list(os.scandir(top))
    except OSError:
        return
    for item in items:
        try:
            if not item.is_dir(follow_symlinks=False):
                continue
            if getattr(item.stat(follow_symlinks=False), "st_reparse_tag", 0) == 0xA0000003:
                continue  # старые скрытые ссылки Windows вроде «Моя музыка»: внутрь не пускают
        except OSError:
            continue
        if item.name.lower() in SKIP or item.name.startswith((".", "$")) or len(found) > 30000:
            continue
        found.setdefault(norm(item.name), item.path)
        if depth > 1:
            walk(item.path, depth - 1, found)


def shell_folder(name):
    """Где Windows на самом деле хранит рабочий стол, музыку и загрузки (их могли перенести или включить OneDrive)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            return os.path.expandvars(winreg.QueryValueEx(key, name)[0])
    except (ImportError, OSError):
        return ""


def desktops(home=None):
    home = home or os.environ.get("USERPROFILE", "")
    paths = [shell_folder("Desktop"), os.path.join(home, "Desktop"), os.path.join(home, "Рабочий стол"),
             os.path.join(home, "OneDrive", "Desktop"), os.path.join(home, "OneDrive", "Рабочий стол"),
             os.path.join(os.environ.get("PUBLIC", ""), "Desktop")]
    found = []
    for path in paths:
        if path and os.path.isdir(path) and path not in found:
            found.append(path)
    return found


def near(home=None):
    """Папки на рабочем столе прямо сейчас. Работает мгновенно, поэтому видит и только что созданные."""
    found = {}
    for path in desktops(home):
        walk(path, 2, found)
        try:
            for item in os.scandir(path):  # ярлыки тоже: папка на столе часто бывает ярлыком
                if item.name.lower().endswith(".lnk"):
                    found.setdefault(norm(item.name[:-4]), item.path)
        except OSError:
            pass
    found.pop("", None)
    return found


def real(path):
    """Куда ведёт ярлык. Для обычной папки возвращает её саму."""
    if not path.lower().endswith(".lnk"):
        return path
    import items
    found = items.target(path)
    if found and os.path.exists(found):
        return found
    import subprocess
    script = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
              "(New-Object -ComObject WScript.Shell).CreateShortcut($env:AZAMAT_LNK).TargetPath")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", script], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=20, env=dict(os.environ, AZAMAT_LNK=path),
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return out.decode("utf-8", "replace").strip().lstrip("\ufeff") or path
    except (OSError, subprocess.TimeoutExpired):
        return path


RUSSIAN = (  # в Проводнике эти папки подписаны по-русски, а на диске названы по-английски
    ("загрузки", "{374DE290-123F-4565-9164-39C4925E467B}", "Downloads"), ("документы", "Personal", "Documents"),
    ("музыка", "My Music", "Music"), ("видео", "My Video", "Videos"), ("изображения", "My Pictures", "Pictures"),
    ("картинки", "My Pictures", "Pictures"), ("фотографии", "My Pictures", "Pictures"), ("рабочий стол", "Desktop", "Desktop"))
LETTERS = {"c": "це си с", "d": "дэ де ди д", "e": "е и", "f": "эф ф", "g": "же джи г"}


def common(home=None):
    home = home or os.environ.get("USERPROFILE", "")
    found = {}
    for name, key, folder in RUSSIAN:
        for path in (shell_folder(key), os.path.join(home, folder)):
            if path and os.path.isdir(path):
                found.setdefault(name, path)
    for letter, names in LETTERS.items():
        if os.path.exists(letter + ":\\"):
            for name in names.split():
                found["диск " + name] = letter.upper() + ":\\"
    return found


def digits(text):
    """«две тысячи двадцать пять» -> «2025», чтобы находить папки с числами."""
    words, out, i = text.split(), [], 0
    while i < len(words):
        value, j = extras.number(words, i)
        if j < len(words) and words[j].startswith("тысяч"):
            rest, k = extras.number(words, j + 1)
            value, j = (value or 1) * 1000 + (rest or 0), (k if rest is not None else j + 1)
        elif words[i] == "тысяча":
            rest, j = extras.number(words, i + 1)
            value, j = 1000 + (rest or 0), max(j, i + 1)
        if value is None:
            out.append(words[i])
            i += 1
        else:
            out.append(str(value))
            i = j
    return " ".join(out)


def search_disk(command, translit, seconds=60, roots=None):
    """Ищет папку по всему компьютеру, если её нет среди известных."""
    if roots is None:
        roots = [os.environ.get("USERPROFILE", "")] + [d + ":\\" for d in "DEFGC" if os.path.exists(d + ":\\")]
    until, best = time.time() + seconds, {}
    for root in roots:
        for top, dirs, _ in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP and not d.startswith((".", "$"))]
            for name in dirs:
                key = norm(name)
                if key and key not in best and match(command, {key: name}, translit):
                    best[key] = os.path.join(top, name)
            if time.time() > until:
                break
        if best:
            break
    return match(command, best, translit)


def children(folder):
    """Вложенные папки по порядку, как в Проводнике."""
    try:
        return sorted((i.path for i in os.scandir(folder) if i.is_dir() and not i.name.startswith((".", "$"))),
                      key=lambda p: natural(os.path.basename(p)))
    except OSError:
        return []


NOISE = set("номер другую любую открой открою открыть открывай зайди включи поставь запусти найди папка папку папке папки на в с из и а есть его ее "
            "эту этот это там здесь мне рабочем рабочий столе стол столом который которая называется название мою моя надо "
            "музыкальная или потом теперь еще пожалуйста один раз".split())


def same_word(a, b):
    if a == b:
        return 1.0
    if min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)):
        return 0.92
    return difflib.SequenceMatcher(None, a, b).ratio()


KAZAKH = str.maketrans("қғәөұүіңһ", "кгаоууинх")
SOUNDS = (("oo", "u"), ("ee", "i"), ("ph", "f"), ("ck", "k"), ("ew", "yu"), ("sh", "sh"), ("ch", "ch"), ("j", "dzh"), ("x", "ks"),
          ("w", "v"), ("q", "k"))


def spoken(part):
    """Как название звучит вслух: «projects» -> «prodzhekts», «қазақ» -> «казак»."""
    part = part.translate(KAZAKH)
    if part.isascii():
        for a, b in SOUNDS:
            part = part.replace(a, b)
        part = re.sub("c(?!h)", "k", part)
    return part


def match(command, known, translit, strict=False):
    """Папка, название которой прозвучало во фразе в любом месте. strict: в остальной фразе не должно быть другого."""
    plain = norm(command)
    said = [w for w in plain.split() if w not in NOISE]
    said += [w for w in digits(plain).split() if w.isdigit() and w not in said]
    numbers = {w for w in said if w.isdigit()} and set(plain.split()) & (set(extras.NUMBERS) | {"тысяч", "тысячи", "тысяча"})
    said = [(w, translit(w)) for w in said if w not in numbers]
    if plain in known:
        return known[plain]
    best, found = 0, None
    for name, path in known.items():
        parts = [p for p in name.split() if p not in NOISE] or name.split()
        total = sum(map(len, parts))
        covered, used = 0, set()
        for part in parts:
            top, who = 0, None
            sound = spoken(part)
            for i, (word, latin) in enumerate(said):
                value = max(same_word(word, part), same_word(latin, part),
                            0 if sound == part else max(same_word(word, sound), same_word(latin, sound))) if not part.isdigit() else float(word == part)
                if value > top:
                    top, who = value, i
            if top >= 0.75:
                covered += len(part) * top
                used.add(who)
        if covered < min(3, total) or covered / total < 0.7:
            continue
        if strict and (len(parts) < 2 or len(used) < len(said)):
            continue
        if covered * covered / total > best:
            best, found = covered * covered / total, path
    return found


def folders(home=None, drives=None):
    found = {}
    home = home or os.environ.get("USERPROFILE", "")
    if drives is None:
        drives = [d + ":\\" for d in "CDEFG" if os.path.exists(d + ":\\")]
    found.update(near(home))
    for name in ("My Music", "Personal", "My Video", "My Pictures", "{374DE290-123F-4565-9164-39C4925E467B}"):
        path = shell_folder(name)
        if path and os.path.isdir(path):
            found.setdefault(norm(os.path.basename(path)), path)
            walk(path, 2, found)
    if home:
        for name in ("Desktop", "OneDrive", "Documents", "Downloads", "Videos", "Music", "Pictures"):
            path = os.path.join(home, name)
            if os.path.isdir(path):
                found.setdefault(norm(name), path)
                walk(path, 2, found)
    for drive in drives:
        walk(drive, 2, found)
    found.pop("", None)
    return found


def desktop_files(home=None):
    found = {}
    home = home or os.environ.get("USERPROFILE", "")
    for top in desktops(home):
        try:
            for item in os.scandir(top):
                base, ext = os.path.splitext(item.name)
                if item.is_file() and ext.lower() not in (".ini", ".lnk", ".url", ".bat", ".cmd", ".ps1", ".vbs", ".js"):
                    found.setdefault(norm(base), item.path)
        except OSError:
            continue
    found.pop("", None)
    return found


MEDIA = (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".oga", ".opus", ".wma", ".aac", ".aif", ".aiff", ".amr", ".mid", ".ape", ".m4b",
         ".3gp", ".mpg", ".mpeg", ".ts", ".flv", ".m4v", ".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv")


def natural(name):
    """Порядок как в Проводнике: 2 раньше 10."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name.lower())]


def media(folder):
    """Песни и видео в папке по порядку, если их нет, то во вложенных папках."""
    found = []
    for top, dirs, files in os.walk(folder):
        dirs.sort(key=natural)
        found += [os.path.join(top, n) for n in sorted(files, key=natural) if n.lower().endswith(MEDIA)]
        if found or top.count(os.sep) - folder.count(os.sep) > 2:
            break
    return found


def steam_root():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            return winreg.QueryValueEx(key, "SteamPath")[0]
    except (ImportError, OSError):
        return None


def steam_games(root=None):
    """Установленные игры Steam, даже если у них нет ярлыка."""
    root = root or steam_root()
    if not root:
        return {}
    libraries, found = [root], {}
    try:
        with open(os.path.join(root, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            libraries += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', f.read())]
    except OSError:
        pass
    for library in libraries:
        apps = os.path.join(library, "steamapps")
        try:
            names = [n for n in os.listdir(apps) if n.startswith("appmanifest_")]
        except OSError:
            continue
        for name in names:
            try:
                with open(os.path.join(apps, name), encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            ident, title = re.search(r'"appid"\s+"(\d+)"', text), re.search(r'"name"\s+"([^"]+)"', text)
            if ident and title and "redistributable" not in title.group(1).lower():
                found.setdefault(norm(title.group(1)), "steam://rungameid/" + ident.group(1))
    return found
