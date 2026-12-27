# -*- coding: utf-8 -*-
"""Сменить голос. Нужен интернет один раз."""
import voice

VOICES = {"1": "dmitri", "2": "ruslan", "3": "denis", "4": "irina"}

print("Сначала закройте окно помощника.")
print("Голоса: 1 - Дмитрий, 2 - Руслан, 3 - Денис, 4 - Ирина (женский)")
voice.install(VOICES.get(input("Напишите цифру и нажмите Enter: ").strip(), "ruslan"))
if voice.make_wav("Привет. Я Азамат."):
    print("\nГотово! Голос проверен. Запустите start.bat")
else:
    print("\nГолос скачался, но не запускается. Пришлите файл voice_log.txt")
voice.stop()
