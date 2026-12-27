# -*- coding: utf-8 -*-
"""Настройка голосом: новые команды и новое имя. Сохраняется в commands.json."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "commands.json")
TEACH = re.compile(r"^когда (?:я )?(?:скажу|говорю) (.+?) (?:то )?(?:открой|открывай|запусти|запускай) (.+)$")


def update(change):
    with open(CONFIG, encoding="utf-8-sig") as f:
        config = json.load(f)
    change(config)
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def handle(assistant, command, resolve):
    say = assistant.actions.system.say
    teach = TEACH.match(command)
    if teach:
        phrase, target = teach.group(1), teach.group(2)
        targets = resolve(target, assistant.programs, assistant.aliases)
        if not targets:
            say("Не нашёл программу " + target)
            return True

        def change(config):
            config.setdefault("aliases", {})[phrase] = targets
            config["learned"] = sorted(set(config.get("learned", []) + [phrase]))

        update(change)
        assistant.aliases[phrase] = targets
        say("Выучил. Теперь говорите: открой " + phrase)
        return True
    if command.startswith("забудь команду "):
        phrase = command[len("забудь команду "):]
        removed = []

        def change(config):
            if phrase in config.get("learned", []):
                config["learned"].remove(phrase)
                config["aliases"].pop(phrase, None)
                removed.append(phrase)

        update(change)
        if removed:
            assistant.aliases.pop(phrase, None)
        say("Забыл." if removed else "Такой выученной команды нет.")
        return True
    if command.startswith("теперь тебя зовут "):
        name = command[len("теперь тебя зовут "):]
        if len(name) < 4 or " " in name:
            say("Нужно одно слово, не короче четырёх букв.")
            return True
        update(lambda config: config.update(name=name))
        assistant.wake = name
        say("Хорошо, теперь меня зовут " + name)
        return True
    return False
