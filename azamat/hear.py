# -*- coding: utf-8 -*-
"""Второе ухо: более точное распознавание речи (модель Vosk 0.54, 26 МБ). Работает отдельным процессом:
если оно не запустится или зависнет, помощник слышит как раньше."""
import base64
import glob
import hashlib
import json
import os
import queue
import subprocess
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "ear")
URL = "https://huggingface.co/alphacep/vosk-model-small-ru/resolve/main/"
FILES = {
    "am/encoder.int8.onnx": "75653125bf3621d86a2b140ffd84a1c3b7610fc8cd49f2b6d70cf5786be0d085",
    "am/decoder.int8.onnx": "435752764fb93c3e3e8d2537b9d008700114c7e126461e7808de30ef4aed4696",
    "am/joiner.int8.onnx": "a93e0afc2c82e94d366157b4a8b5f4cba6973ddea8f36ac94010b430be7823f1",
    "lang/tokens.txt": "93bbbc0bae6b78c0bbb743d4aa9fded3bb5ff3aac5f0200e3a769a5a05e0fdf6",
    "lang/unigram_500.vocab": "b159479dd209823a82698ea4092b2627272d96fbe616b91409ed02bc6cfb8df4",
}
HIDE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def path(name):
    return os.path.join(FOLDER, name.rsplit("/", 1)[-1])


def have_files():
    return all(os.path.exists(path(n)) for n in FILES)


def fetch():
    """Скачивает модель один раз и проверяет каждый файл."""
    os.makedirs(FOLDER, exist_ok=True)
    for name, digest in FILES.items():
        if os.path.exists(path(name)):
            continue
        request = urllib.request.Request(URL + name, headers={"User-Agent": "installer"})
        with urllib.request.urlopen(request, timeout=120) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise OSError("файл %s скачался с ошибкой" % name)
        with open(path(name) + ".part", "wb") as f:
            f.write(data)
        os.replace(path(name) + ".part", path(name))


class Ear:
    def __init__(self):
        self.process, self.lines, self.failed = None, None, 0
        self.ready = False

    def prepare(self):
        """В фоне: поставить, скачать и запустить. Без интернета попробует ещё раз позже."""
        for wait in (0, 60, 300, 900, 3600, 3600, 3600):
            time.sleep(wait)
            try:
                if not have_files():
                    print("Скачиваю улучшенный слух, около 30 МБ. Помощник уже работает.")
                    fetch()
                if self.start():
                    print("Улучшенный слух включён.")
                    return
                subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary", ":all:", "sherpa-onnx"], check=True, timeout=900,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDE)
                if self.start():
                    print("Улучшенный слух включён.")
                    return
                self.log("не запустился")
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                self.log(repr(error))

    @staticmethod
    def log(text):
        try:
            with open(os.path.join(HERE, "ear_log.txt"), "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (time.strftime("%d.%m %H:%M"), text))
        except OSError:
            pass

    def start(self):
        self.stop()
        with open(os.path.join(FOLDER, "error.txt"), "wb") as errors:
            self.process = subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "hear.py"), "--serve"], cwd=HERE,
                                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, creationflags=HIDE)
        self.lines = queue.Queue()
        threading.Thread(target=self.read, args=(self.process, self.lines), daemon=True).start()
        self.ready = self.answer(60) == "готов"
        if not self.ready:
            self.stop()
        return self.ready

    @staticmethod
    def read(process, lines):
        for line in process.stdout:
            lines.put(line)
        lines.put(None)

    def answer(self, limit):
        try:
            line = self.lines.get(timeout=limit)
            return json.loads(line.decode("ascii")) if line else None
        except (queue.Empty, ValueError):
            return None

    def stop(self):
        self.ready = False
        if self.process and self.process.poll() is None:
            self.process.kill()
        self.process = None

    def hear(self, chunks, rate, words):
        """(с подсказкой, без подсказки) или None, если второе ухо не работает."""
        if not self.ready:
            return None
        try:
            task = {"rate": rate, "words": words, "sound": base64.b64encode(b"".join(chunks)).decode("ascii")}
            self.process.stdin.write(json.dumps(task).encode("ascii") + b"\n")
            self.process.stdin.flush()
            found = self.answer(6)
        except OSError:
            found = None
        if isinstance(found, list) and len(found) == 2:
            self.failed = 0
            return found
        self.failed += 1
        self.log("не ответил")
        self.stop()
        if self.failed < 3:
            threading.Thread(target=self.start, daemon=True).start()
        return None


def serve():
    """Отдельный процесс: читает запись, отвечает текстом."""
    import array
    out = os.fdopen(os.dup(1), "wb", buffering=0)
    os.dup2(2, 1)  # чужие сообщения не должны попасть в ответы
    if os.name == "nt":  # в Windows бывает своя старая onnxruntime.dll, берём ту, что в пакете
        import ctypes
        import importlib.util
        runtime = os.path.join(HERE, "voice", "piper")  # библиотеки Microsoft, которые поставил голос
        for name in ("vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll"):
            if os.path.exists(os.path.join(runtime, name)):
                ctypes.WinDLL(os.path.join(runtime, name))
        spec = importlib.util.find_spec("sherpa_onnx")
        for top in (list(spec.submodule_search_locations) if spec else []):
            os.add_dll_directory(os.path.join(top, "lib")) if os.path.isdir(os.path.join(top, "lib")) else None
            for dll in glob.glob(os.path.join(top, "**", "onnxruntime.dll"), recursive=True):
                ctypes.WinDLL(dll)
    import sherpa_onnx
    os.chdir(FOLDER)  # пути без русских букв
    engine = sherpa_onnx.OfflineRecognizer.from_transducer(
        "encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt", num_threads=2 if (os.cpu_count() or 1) > 2 else 1,
        model_type="transducer", decoding_method="modified_beam_search", hotwords_score=2.0, modeling_unit="bpe",
        bpe_vocab="unigram_500.vocab")

    def text_of(sound, rate, words):
        stream = engine.create_stream(hotwords="/".join(words)) if words else engine.create_stream()
        stream.accept_waveform(rate, sound)
        engine.decode_stream(stream)
        return " ".join(stream.result.text.lower().split())

    def reply(value):
        out.write(json.dumps(value).encode("ascii") + b"\n")

    text_of([0.0] * 16000, 16000, ["азамат"])
    reply("готов")
    for line in sys.stdin.buffer:
        task = json.loads(line)
        sound = array.array("h", base64.b64decode(task["sound"]))
        sound = [v / 32768.0 for v in sound]
        reply([text_of(sound, task["rate"], task["words"]), text_of(sound, task["rate"], [])])


if __name__ == "__main__" and "--serve" in sys.argv:
    serve()
