# -*- coding: utf-8 -*-
"""Следит за компьютером и подсказывает, что сделать. Без интернета."""
import os
import shutil
import threading
import time

import extras


def disk_free_gb():
    return shutil.disk_usage(os.environ.get("SystemDrive", "") + os.sep).free // 2 ** 30


def advice(memory, free_gb):
    tips = []
    if memory >= 85:
        tips.append("Память занята на %d процентов, компьютер может тормозить. "
                    "Советую закрыть лишние программы и вкладки в браузере." % memory)
    if free_gb < 10:
        tips.append("На диске осталось всего %d гигабайт. Советую очистить корзину и загрузки." % free_gb)
    return " ".join(tips)


def handle(command, say):
    if command not in ("как компьютер", "проверь компьютер", "почему тормозит", "что с компьютером"):
        return False
    memory, free = extras.memory_percent(), disk_free_gb()
    say(advice(memory, free) or "Всё в порядке. Память занята на %d процентов, на диске свободно %d гигабайт."
        % (memory, free))
    return True


def watch(say):
    """Проверяет раз в минуту, а напоминает о проблеме не чаще раза в полчаса."""
    def loop():
        last = 0
        while True:
            try:
                tip = advice(extras.memory_percent(), disk_free_gb())
                if tip and time.time() - last > 1800:
                    say(tip)
                    last = time.time()
            except (OSError, AttributeError):
                return
            time.sleep(60)
    threading.Thread(target=loop, daemon=True).start()
