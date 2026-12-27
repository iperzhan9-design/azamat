# -*- coding: utf-8 -*-
"""Один раз скачивает движок llama.cpp и маленькую модель. Дальше интернет не нужен."""
import io
import json
import os
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "brain")
RELEASES = "https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10"
MODEL = "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "installer"}), timeout=60)


os.makedirs(FOLDER, exist_ok=True)
if not os.path.exists(os.path.join(FOLDER, "llama-server.exe")):
    print("1/2 Скачиваю движок llama.cpp...")
    asset = next((a["browser_download_url"] for r in json.load(get(RELEASES)) for a in r["assets"]
                  if a["name"].endswith("bin-win-cpu-x64.zip")), None)
    if not asset:
        sys.exit("Не нашёл сборку llama.cpp для Windows.")
    zipfile.ZipFile(io.BytesIO(get(asset).read())).extractall(FOLDER)

target = os.path.join(FOLDER, "model.gguf")
if not os.path.exists(target):
    print("2/2 Скачиваю модель (около 1 ГБ, подождите)...")
    with get(MODEL) as source, open(target + ".part", "wb") as out:
        total, done, shown = int(source.headers.get("Content-Length", 0)), 0, -1
        while True:
            block = source.read(1 << 20)
            if not block:
                break
            out.write(block)
            done += len(block)
            percent = done * 100 // total if total else 0
            if percent // 5 != shown:
                shown = percent // 5
                print(" %d%%" % percent)
    if total and done != total:
        sys.exit("Скачалось не всё, запустите ещё раз.")
    os.replace(target + ".part", target)
print("\nГотово! Скажите: Азамат, давай поговорим")
