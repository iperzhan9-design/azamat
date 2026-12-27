# -*- coding: utf-8 -*-
"""Настройка голосом: голос, скорость речи, имя хозяина, автозапуск. И установка программ из каталога Microsoft (winget)."""
import difflib
import os
import re
import subprocess
import threading
import urllib.parse

import learn
import voice

HERE = os.path.dirname(os.path.abspath(__file__))
HIDE = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MENU = re.compile(r"^(?:настрой себя|настройки|открой свои настройки|что (?:можно|я могу) (?:в тебе )?настроить|как тебя настроить)$")
SPEED = re.compile(r"^(?:говори|разговаривай|отвечай)(?: чуть| немного)? (быстрее|медленнее|помедленнее|побыстрее|нормально|обычно)$")
VOICE = re.compile(r"^(?:поменяй|смени|измени|поставь)(?: себе| свой| другой)* голос(?: на)?(?: (.+))?$")
OWNER = re.compile(r"^(?:меня зовут|называй меня|зови меня|обращайся ко мне) (\w{2,20})$")
START_ON = re.compile(r"^(?:включайся|запускайся|включись|запускай себя)(?: сам)?(?: вместе с (?:компьютером|виндовс)| при включении(?: компьютера)?| когда (?:компьютер включается|включается компьютер|я включаю компьютер|включу компьютер))$")
START_OFF = re.compile(r"^не (?:включайся|запускайся)(?: сам)?(?: вместе с компьютером| при включении(?: компьютера)?)?$")
VOICES = {"мужской": "ruslan", "руслан": "ruslan", "денис": "denis", "дмитрий": "dmitri", "женский": "irina", "ирина": "irina"}
INSTALL = re.compile(r"^(?:(?:установи|скачай и установи|найди и установи|установить)(?: мне)?(?: программу| приложение| игру)?|(?:скачай|поставь)(?: мне)? (?:программу|приложение|игру))"
                     r"(?: (?:с|на) официальн\w+ сайт\w)? (.+?)(?: (?:с|на) официальн\w+ сайт\w)?(?: и (?:открой|запусти)(?: ее| его)?)?$"
                     r"|^(?:найди|скачай)(?: мне)?(?: (?:с|на) официальн\w+ сайт\w)? (.+?)(?: (?:с|на) официальн\w+ сайт\w)? и установи(?: ее| его)?(?: и (?:открой|запусти)(?: ее| его)?)?$")
CATALOG = {
    "хром гугл хром": "Google.Chrome", "телеграм": "Telegram.TelegramDesktop", "влс вэлси плеер влц": "VideoLAN.VLC", "обс обс студио": "OBSProject.OBSStudio",
    "капкат кап кат": "ByteDance.CapCut", "зум": "Zoom.Zoom", "дискорд": "Discord.Discord", "стим": "Valve.Steam", "архиватор семь зип": "7zip.7zip",
    "фаерфокс мозила файрфокс": "Mozilla.Firefox", "нотпад": "Notepad++.Notepad++", "аудасити": "Audacity.Audacity", "гимп": "GIMP.GIMP.3",
    "блендер": "BlenderFoundation.Blender", "вижуал студио код": "Microsoft.VisualStudioCode", "опера": "Opera.Opera", "яндекс браузер": "Yandex.Browser",
    "торрент кубиторрент": "qBittorrent.qBittorrent", "спотифай": "Spotify.Spotify", "шоткат": "Meltytech.Shotcut", "кденлайв": "KDE.Kdenlive",
    "хендбрейк": "HandBrake.HandBrake", "винрар": "RARLab.WinRAR", "офис либре офис либреофис": "TheDocumentFoundation.LibreOffice", "энидеск анидеск": "AnyDesk.AnyDesk",
    "эпик геймс": "EpicGames.EpicGamesLauncher", "клауд клод": "Anthropic.Claude", "опеншот": "OpenShot.OpenShot", "канва": "Canva.Canva"}
SHORTCUT = ("$p=[Environment]::GetFolderPath('Startup')+'\\Azamat.lnk'; if ($env:AZAMAT_ON -eq '1') "
            "{$s=(New-Object -ComObject WScript.Shell).CreateShortcut($p); $s.TargetPath=$env:AZAMAT_HOME+'\\start.bat'; "
            "$s.WorkingDirectory=$env:AZAMAT_HOME; $s.WindowStyle=7; $s.Save(); if (-not (Test-Path $p)) {exit 1}} "
            "elseif (Test-Path $p) {Remove-Item $p}")


def package(name):
    """(название, код в каталоге) или None."""
    known = {}
    for words, ident in CATALOG.items():
        known[words] = ident
        parts = words.split()
        for i in range(len(parts)):
            for j in range(i + 1, len(parts) + 1):
                known.setdefault(" ".join(parts[i:j]), ident)
    for common in ("код", "студио", "кат", "кап", "офис либре", "семь", "зип", "геймс", "плеер", "гугл", "яндекс", "браузер"):
        known.pop(common, None)
    near = difflib.get_close_matches(name, known, 1, 0.8)
    return (near[0], known[near[0]]) if near else None


def winget(args, limit=1800):
    """Код завершения или None, если winget на компьютере нет."""
    local = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", "winget.exe")
    for exe in ("winget", local):
        try:
            return subprocess.call([exe] + args, stdin=subprocess.DEVNULL, creationflags=HIDE, timeout=limit)
        except FileNotFoundError:
            continue
        except (OSError, subprocess.TimeoutExpired):
            return 1
    return None


class Tune:
    def __init__(self, assistant, config):
        self.a, self.worker = assistant, None
        self.speed = config.get("speed", 1.0)
        voice.speed = self.speed

    def mine(self, command):
        return bool(MENU.match(command) or SPEED.match(command) or VOICE.match(command) or OWNER.match(command)
                    or START_ON.match(command) or START_OFF.match(command) or self.install_name(command))

    @staticmethod
    def install_name(command):
        found = INSTALL.match(command)
        name = (found.group(1) or found.group(2)) if found else ""
        return "" if re.match(r"^(?:обновлени|новую верси|разговор|чат|мозг|модель|звук|голос|себ)", name) else name

    def back(self, work):
        if self.worker and self.worker.is_alive():
            self.a.actions.system.say("Подождите, ещё не закончил прошлое.")
            return
        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def handle(self, command):
        say = self.a.actions.system.say
        if MENU.match(command):
            print("  говори быстрее / говори медленнее / говори нормально\n  поменяй голос на женский, мужской, денис, дмитрий\n  называй меня <имя>"
                  "\n  теперь тебя зовут <имя>\n  мой город <город>\n  включайся вместе с компьютером / не включайся сам\n  научись <задача>")
            say("Можно менять мой голос и скорость речи, моё имя, ваше имя, ваш город и автозапуск. Примеры на экране.")
            return True
        speed = SPEED.match(command)
        if speed:
            word = speed.group(1)
            step = -0.15 if "быстрее" in word else 0.15 if "медленнее" in word else 0
            self.speed = round(min(1.6, max(0.55, self.speed + step)), 2) if step else 1.0
            voice.speed = self.speed
            voice.stop()  # новая скорость со следующей фразы
            learn.update(lambda config: config.update(speed=self.speed))
            say("Хорошо, теперь говорю так.")
            return True
        owner = OWNER.match(command)
        if owner:
            name = owner.group(1).capitalize()
            self.a.config_owner = self.a.brain.owner = name
            learn.update(lambda config: config.update(owner=name))
            say("Хорошо, %s." % name)
            return True
        asked = VOICE.match(command)
        if asked:
            near = difflib.get_close_matches(asked.group(1) or "", VOICES, 1, 0.7)
            if not near:
                say("Какой голос поставить: мужской, женский, Денис или Дмитрий? Скажите: поменяй голос на женский.")
            elif not self.a.actions.system.online():
                say("Чтобы скачать голос, один раз нужен интернет.")
            else:
                def work():
                    try:
                        voice.install(VOICES[near[0]])
                        say("Теперь у меня такой голос.")
                    except (OSError, ValueError, KeyError) as error:
                        voice.log("Смена голоса: %r" % error)
                        say("Голос скачать не получилось. Попробуйте позже.")
                say("Скачиваю голос, около минуты.")
                self.back(work)
            return True
        on = START_ON.match(command)
        if on or START_OFF.match(command):
            done = self.a.actions.system.autostart(bool(on))
            say(("Теперь буду включаться вместе с компьютером." if on else "Больше сам не включаюсь.") if done else "Не получилось изменить автозапуск.")
            return True
        name = self.install_name(command)
        if name:
            self.install(name)
            return True
        return False

    def install(self, name):
        say, found = self.a.actions.system.say, package(name)
        if not self.a.actions.system.online():
            say("Чтобы установить программу, нужен интернет.")
            return
        if not found:  # чего нет в проверенном списке, сам не ставлю: открываю поиск официального сайта
            self.a.actions.system.open("https://www.google.com/search?q=" + urllib.parse.quote(name + " официальный сайт скачать"))
            say("Этой программы нет в моём проверенном списке. Открыл поиск, выберите официальный сайт сами.")
            return
        title, ident = found

        def work():
            say("Устанавливаю %s. Если Windows спросит разрешение, нажмите да." % title)
            code = self.a.actions.system.winget(["install", "--id", ident, "-e", "--source", "winget", "--silent", "--accept-package-agreements",
                                                 "--accept-source-agreements", "--disable-interactivity"])
            if code is None:
                self.a.actions.system.open("https://www.google.com/search?q=" + urllib.parse.quote(title + " официальный сайт скачать"))
                say("В этой Windows нет установщика программ. Открыл поиск официального сайта.")
            elif code == 0:
                self.a.index()
                say("Установил. Скажите: открой %s." % title)
            else:
                print("winget код", code)
                say("Установить не получилось. Возможно, программа уже стоит или Windows не разрешила.")
        self.a.ask("Установить %s, официальная программа %s? Скажите да или нет." % (title, ident.split(".")[0]), lambda: self.back(work))
