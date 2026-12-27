# -*- coding: utf-8 -*-
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
NAME = "vosk-model-small-ru-0.22"
URL = "https://alphacephei.com/vosk/models/%s.zip" % NAME

print("1/2 Устанавливаю библиотеки...")
subprocess.check_call([sys.executable, "-m", "pip", "install", "vosk", "sounddevice"])
if not os.path.exists(os.path.join("model", "am", "final.mdl")):
    shutil.rmtree("model", ignore_errors=True)
    shutil.rmtree(NAME, ignore_errors=True)
    print("2/2 Скачиваю русскую модель речи (около 45 МБ)...")
    urllib.request.urlretrieve(URL, "model.zip")
    with zipfile.ZipFile("model.zip") as z:
        z.extractall()
    os.rename(NAME, "model")
    os.remove("model.zip")
print("\nГотово! Теперь интернет не нужен. Запустите start.bat")
