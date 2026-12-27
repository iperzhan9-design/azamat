# -*- coding: utf-8 -*-
"""Разговор с маленькой языковой моделью на самом компьютере (llama.cpp). Без интернета."""
import json
import os
import subprocess
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "brain")
URL = "http://127.0.0.1:8089"
START = ("давай поговорим", "поговорим", "режим разговора")
STOP = ("хватит", "стоп разговор", "конец разговора", "пока")
ASK = ("скажи ", "объясни ", "расскажи ", "ответь ", "посоветуй ", "вопрос ")


class Brain:
    def __init__(self, owner=""):
        self.owner = owner
        self.server = None
        self.history = []
        self.chatting = False

    def installed(self):
        return os.path.exists(os.path.join(FOLDER, "model.gguf"))

    def start(self):
        if self.server and self.server.poll() is None:
            return True
        # пути относительные: программа не должна зависеть от русских букв в адресе папки
        self.server = subprocess.Popen(
            [os.path.join(FOLDER, "llama-server.exe"), "-m", "model.gguf", "-c", "2048",
             "--host", "127.0.0.1", "--port", "8089"],
            cwd=FOLDER, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(180):
            if self.server.poll() is not None:
                return False
            try:
                urllib.request.urlopen(URL + "/health", timeout=2).close()
                return True
            except OSError:
                time.sleep(1)
        return False

    def stop(self):
        self.chatting = False
        self.history = []
        if self.server:
            self.server.terminate()
            self.server = None

    def messages(self, question):
        system = ("Ты голосовой помощник. Отвечай только по-русски, коротко, одним-тремя предложениями. "
                  "Если не знаешь, так и скажи.")
        if self.owner:
            system += " Твоего хозяина зовут %s." % self.owner
        return [{"role": "system", "content": system}] + self.history[-6:] + [{"role": "user", "content": question}]

    def answer(self, question):
        body = json.dumps({"messages": self.messages(question), "max_tokens": 160, "temperature": 0.5}).encode()
        request = urllib.request.Request(URL + "/v1/chat/completions", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=600) as response:
            text = json.load(response)["choices"][0]["message"]["content"].strip()
        self.history += [{"role": "user", "content": question}, {"role": "assistant", "content": text}]
        return text

    def reply(self, question, say):
        if not self.installed():
            say("Разговор ещё не установлен. Запустите файл install brain.")
        elif not self.start():
            say("Не получилось запустить модель. Возможно, не хватает памяти.")
        else:
            print("Думаю...")
            try:
                say(self.answer(question))
            except (OSError, KeyError, ValueError):
                say("Не получилось ответить.")

    def handle(self, command, say):
        """True, если это разговор."""
        if command in START:
            self.chatting = True
            say("Давайте. Говорите без имени. Чтобы закончить, скажите: хватит.")
            return True
        if self.chatting and command in STOP:
            self.stop()
            say("Хорошо, закончили.")
            return True
        if command.startswith(ASK):
            self.reply(command, say)
            return True
        return False
