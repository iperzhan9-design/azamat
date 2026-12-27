# -*- coding: utf-8 -*-
"""«Исправь свои ошибки»: помощник сам скачивает исправленную версию и перезапускается."""
import hashlib
import io
import json
import os
import re
import shutil
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = "https://raw.githubusercontent.com/iperzhan9-design/azamat/main/"
BACKUP = os.path.join(HERE, "backup")
FLAG = os.path.join(HERE, "updated.flag")
RESTART = 42
KEEP = ("commands.json", "start.bat")  # настройки не трогаем, а start.bat сейчас работает
NAME = re.compile(r"^azamat/([\w-]+\.(?:py|bat|txt|json))$")


def get(name):
    with urllib.request.urlopen(SOURCE + name, timeout=60) as r:
        return r.read()


def unpack(data):
    """Проверяет архив целиком до того, как менять хоть один файл."""
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for item in z.namelist():
            found = NAME.match(item)
            if not found:
                raise ValueError("лишний файл в архиве: " + item)
            if found.group(1) not in KEEP:
                files[found.group(1)] = z.read(item)
    for name, body in files.items():
        if name.endswith(".py"):
            compile(body.decode("utf-8"), name, "exec")
    if "azamat.py" not in files:
        raise ValueError("в архиве нет помощника")
    return files


def update(current, fetch=get):
    """'new' если обновился, 'same' если новее нет, 'none' если обновления ещё не выложены, 'error' если не вышло."""
    try:
        info = json.loads(fetch("version.json").decode("utf-8"))
        if int(info["version"]) <= int(current):
            return "same"
        data = fetch("azamat_update.zip")
        if hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise ValueError("файл скачался с ошибкой")
        files = unpack(data)
        shutil.rmtree(BACKUP, ignore_errors=True)
        os.makedirs(BACKUP)
        for name in files:
            if os.path.exists(os.path.join(HERE, name)):
                shutil.copy2(os.path.join(HERE, name), BACKUP)
        open(FLAG, "w").close()  # если новая версия упадёт, start.bat вернёт старую
        for name, body in files.items():
            path = os.path.join(HERE, name)
            with open(path + ".part", "wb") as f:
                f.write(body)
            os.replace(path + ".part", path)
        return "new"
    except urllib.error.HTTPError as error:
        return "none" if error.code == 404 else "error"
    except (OSError, ValueError, KeyError, SyntaxError, zipfile.BadZipFile) as error:
        print("Обновление:", error)
        return "error"


TRIED = os.path.join(HERE, "tried.txt")


def newer(current, fetch=get):
    """Номер новой версии или 0."""
    try:
        number = int(json.loads(fetch("version.json").decode("utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return 0
    return number if number > int(current) else 0


def tried(number):
    """Эту версию уже ставили сами. Если она упала и вернулась старая, второй раз сами не ставим."""
    try:
        with open(TRIED, encoding="utf-8") as f:
            return str(number) in f.read().split()
    except OSError:
        return False


def mark(number):
    try:
        with open(TRIED, "a", encoding="utf-8") as f:
            f.write("%s\n" % number)
    except OSError:
        pass
