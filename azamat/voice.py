# -*- coding: utf-8 -*-
"""Голос без интернета: живой голос Piper, а если он не запускается, обычный голос Windows."""
import hashlib
import io
import json
import os
import queue
import subprocess
import threading
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "voice")
ENGINE_DIR = os.path.join(FOLDER, "piper")
EXE = os.path.join(ENGINE_DIR, "piper.exe")
MODEL = os.path.join(FOLDER, "voice.onnx")
LOG = os.path.join(HERE, "voice_log.txt")
RUNTIME = ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")  # без них piper.exe не запускается
HIDE = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENGINE_URL = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_windows_amd64.zip"
VOICE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/{0}/medium/ru_RU-{0}-medium.onnx"
_lock = threading.Lock()
speed = 1.0  # больше: медленнее
_piper = None
_used = 0.0
_broken = False
_quiet_after = 0.0


def busy():
    """Говорит ли помощник сейчас. В это время микрофон не слушаем, чтобы он не отвечал сам себе."""
    return time.time() < _quiet_after


def ready():
    return all(os.path.exists(p) for p in (EXE, MODEL, MODEL + ".json"))


def missing_runtime():
    return [n for n in RUNTIME if not os.path.exists(os.path.join(ENGINE_DIR, n))]


def add_runtime():
    """Кладёт рядом с piper.exe библиотеки Microsoft (около 2 МБ, пакет msvc-runtime с pypi.org)."""
    with urllib.request.urlopen("https://pypi.org/pypi/msvc-runtime/json", timeout=30) as r:
        files = json.load(r)["urls"]
    chosen = [f for f in files if f["filename"].endswith("win_amd64.whl")][0]
    with urllib.request.urlopen(chosen["url"], timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != chosen["digests"]["sha256"]:
        raise OSError("файл скачался с ошибкой")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            base = name.rsplit("/", 1)[-1].lower()
            if base in RUNTIME:
                with open(os.path.join(ENGINE_DIR, base), "wb") as f:
                    f.write(z.read(name))
    if missing_runtime():
        raise OSError("в пакете нет нужных библиотек")


def fix_config():
    """Piper падает, если в описании голоса есть звук из двух знаков. Убираем такие записи, речь от этого не меняется."""
    path = MODEL + ".json"
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    table = config.get("phoneme_id_map", {})
    good = {k: v for k, v in table.items() if len(k) == 1}
    if len(good) != len(table):
        config["phoneme_id_map"] = good
        with open(path + ".part", "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False)
        os.replace(path + ".part", path)


def download(url):
    print("Скачиваю", url.rsplit("/", 1)[-1])
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "installer"}), timeout=120) as r:
        return r.read()


def put(path, data):
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def install(name):
    """Скачивает Piper и голос."""
    url = VOICE_URL.format(name)
    os.makedirs(FOLDER, exist_ok=True)
    if not os.path.exists(EXE):
        with zipfile.ZipFile(io.BytesIO(download(ENGINE_URL))) as z:
            z.extractall(FOLDER)
    config, model = download(url + ".json"), download(url)
    stop()
    put(MODEL + ".json", config)
    put(MODEL, model)
    fix_config()
    if missing_runtime():
        add_runtime()


def prepare(default="ruslan"):
    """При запуске: поставить живой голос, если его нет, и починить, если он сломан. Работает в фоне."""
    global _broken
    problems = (OSError, KeyError, IndexError, ValueError, zipfile.BadZipFile)
    try:
        if ready():
            fix_config()
            if missing_runtime():
                add_runtime()
        else:
            print("Ставлю живой голос, это около 90 МБ. Помощник уже работает, можно говорить.")
            install(default)
        _broken = False
    except problems as error:
        log("Подготовка голоса: %r" % error)
        if not ready():
            print("Живой голос скачаю, когда будет интернет. Пока говорю обычным.")


def log(text):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%d.%m %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def stop():
    global _piper
    process, _piper = _piper, None
    if process:
        process.kill()
        process.wait()


def idle_watch():
    """Через три минуты тишины выгружает живой голос из памяти: на слабом компьютере она нужнее."""
    while True:
        time.sleep(30)
        if _piper and time.time() - _used > 180 and _lock.acquire(blocking=False):
            try:
                stop()
            finally:
                _lock.release()


def _reader(process, lines):
    for line in process.stdout:
        lines.put(line)
    lines.put(None)


def _start():
    """Piper держим открытым: модель загружается один раз, и дальше ответы звучат сразу."""
    global _piper, _lines
    with open(os.path.join(FOLDER, "piper_error.txt"), "wb") as errors:
        _piper = subprocess.Popen(
            [EXE, "--model", "voice.onnx", "--espeak_data", os.path.join("piper", "espeak-ng-data"),
             "--json-input", "--output_dir", ".", "--length_scale", str(speed)],
            cwd=FOLDER, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, creationflags=HIDE)
    _lines = queue.Queue()
    threading.Thread(target=_reader, args=(_piper, _lines), daemon=True).start()


def make_wav(text):
    """True, если Piper сделал звук. Причину неудачи пишет в voice_log.txt."""
    global _used
    _used = time.time()
    wav = os.path.join(FOLDER, "say.wav")
    code = None
    try:
        if os.path.exists(wav):
            os.remove(wav)
        if _piper is None or _piper.poll() is not None:
            _start()
        line = json.dumps({"text": " ".join(text.split()), "output_file": "say.wav"})
        _piper.stdin.write(line.encode("ascii") + b"\n")
        _piper.stdin.flush()
        done = _lines.get(timeout=60)
        if done is not None and os.path.exists(wav) and os.path.getsize(wav) > 100:
            return True
        code = _piper.wait(5)
    except (OSError, subprocess.TimeoutExpired, queue.Empty) as error:
        log("Piper: %r" % error)
        code = _piper.poll() if _piper else None
    stop()
    try:
        with open(os.path.join(FOLDER, "piper_error.txt"), "rb") as f:
            tail = f.read().decode("utf-8", "replace")[-400:]
    except OSError:
        tail = ""
    log("Piper: код %s. %s" % ("нет" if code is None else "0x%X" % (code & 0xFFFFFFFF), tail))
    return False


def windows_voice(text, limit=60):
    script = ("Add-Type -AssemblyName System.Speech; "
              "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$v = $s.GetInstalledVoices() | Where-Object {$_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'ru-RU'} "
              "| Select-Object -First 1; "
              "if (-not $v) {exit 3}; $s.SelectVoice($v.VoiceInfo.Name); $s.Speak($env:AZAMAT_SAY)")
    try:
        code = subprocess.call(["powershell", "-NoProfile", "-Command", script],
                               env=dict(os.environ, AZAMAT_SAY=text), creationflags=HIDE,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=limit)
    except (OSError, subprocess.TimeoutExpired) as error:
        log("Голос Windows: %r" % error)
        return
    if code == 3:
        print("В Windows нет русского голоса.")
    if code:
        log("Голос Windows: код %d" % code)


def _sound(action, limit):
    """Пока звучит речь, микрофон не слушаем. limit не даёт оглохнуть навсегда, если что-то зависнет."""
    global _quiet_after
    _quiet_after = time.time() + limit
    try:
        return action()
    finally:
        _quiet_after = time.time() + 0.3


def _play(text):
    global _broken
    limit = 4 + len(text) / 8
    try:
        with _lock:  # фразы по очереди, чтобы не накладывались
            if ready() and not _broken:
                if make_wav(text):
                    import winsound
                    path = os.path.join(FOLDER, "say.wav")
                    _sound(lambda: winsound.PlaySound(path, winsound.SND_FILENAME), limit)
                    return
                _broken = True
                print("Живой голос не запустился, говорю обычным. Причина записана в voice_log.txt")
            _sound(lambda: windows_voice(text, limit + 10), limit + 10)
    except Exception as error:  # из-за голоса помощник не должен падать
        log("Голос: %r" % error)


class Speech:
    def __init__(self, text):
        self.thread = threading.Thread(target=_play, args=(text,), daemon=True)
        self.thread.start()

    def wait(self):
        self.thread.join()
