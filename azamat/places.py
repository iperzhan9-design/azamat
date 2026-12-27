# -*- coding: utf-8 -*-
"""Папки, файлы с рабочего стола и игры Steam, чтобы открывать их по названию."""
import os
import re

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
        except OSError:
            continue
        if item.name.lower() in SKIP or item.name.startswith((".", "$")) or len(found) > 8000:
            continue
        found.setdefault(norm(item.name), item.path)
        if depth > 1:
            walk(item.path, depth - 1, found)


def folders(home=None, drives=None):
    found = {}
    home = home or os.environ.get("USERPROFILE", "")
    if drives is None:
        drives = [d + ":\\" for d in "CDEFG" if os.path.exists(d + ":\\")]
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
    for top in (os.path.join(home, "Desktop"), os.path.join(home, "OneDrive", "Desktop")):
        try:
            for item in os.scandir(top):
                base, ext = os.path.splitext(item.name)
                if item.is_file() and ext.lower() not in (".ini", ".lnk", ".url", ".bat", ".cmd", ".ps1", ".vbs", ".js"):
                    found.setdefault(norm(base), item.path)
        except OSError:
            continue
    found.pop("", None)
    return found


MEDIA = (".mp3", ".wav", ".flac", ".m4a", ".ogg", ".wma", ".aac", ".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv")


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
