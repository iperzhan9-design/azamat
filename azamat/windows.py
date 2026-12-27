# -*- coding: utf-8 -*-
"""Открытые окна Windows: найти и вежливо закрыть (как крестиком, программа успеет спросить о сохранении)."""
import os
import time


def _api():
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [proc, wintypes.LPARAM]
    for name in ("IsWindowVisible", "GetWindowTextLengthW"):
        getattr(user, name).argtypes = [wintypes.HWND]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.GetForegroundWindow.restype = wintypes.HWND
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                  ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetConsoleWindow.restype = wintypes.HWND
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user.IsIconic.argtypes = [wintypes.HWND]
    return ctypes, wintypes, user, kernel, proc


def _info(api, hwnd):
    ctypes, wintypes, user, kernel, _ = api
    title = ctypes.create_unicode_buffer(user.GetWindowTextLengthW(hwnd) + 1)
    user.GetWindowTextW(hwnd, title, len(title))
    pid, exe = wintypes.DWORD(), ""
    user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    process = kernel.OpenProcess(0x1000, False, pid.value)
    if process:
        path, size = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
        if kernel.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size)):
            exe = os.path.basename(path.value)
        kernel.CloseHandle(process)
    return hwnd, title.value, exe


def visible():
    """Список (окно, заголовок, файл программы) без рабочего стола и окна самого помощника."""
    api = _api()
    _, _, user, kernel, proc = api
    found, own = [], kernel.GetConsoleWindow()

    def each(hwnd, _param):
        if hwnd != own and user.IsWindowVisible(hwnd) and user.GetWindowTextLengthW(hwnd):
            item = _info(api, hwnd)
            if item[1] != "Program Manager" and "start.bat" not in item[1].lower():
                found.append(item)
        return True

    user.EnumWindows(proc(each), 0)
    return found


def active():
    hwnd = _api()[2].GetForegroundWindow()
    return hwnd if any(w[0] == hwnd for w in visible()) else None


def close(hwnd):
    _api()[2].PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE


def keys(*codes):
    user = _api()[2]
    for k in codes:
        user.keybd_event(k, 0, 0, 0)
    for k in reversed(codes):
        user.keybd_event(k, 0, 2, 0)
    time.sleep(0.25)


def front(hwnd):
    """Вывести окно вперёд. Windows разрешает это не всегда, поэтому пробуем двумя способами."""
    user = _api()[2]
    if user.GetForegroundWindow() == hwnd:
        return True
    if user.IsIconic(hwnd):
        user.ShowWindow(hwnd, 9)
    keys(0x12)  # Alt: после него Windows разрешает сменить окно
    user.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    if user.GetForegroundWindow() != hwnd:
        user.ShowWindow(hwnd, 6)
        user.ShowWindow(hwnd, 9)
        time.sleep(0.4)
    return user.GetForegroundWindow() == hwnd


def title(hwnd):
    return _info(_api(), hwnd)[1]


def close_tab(hwnd, fits):
    """Найти в браузере вкладку, у которой подходит заголовок, и закрыть только её."""
    if not front(hwnd):
        return False
    first = title(hwnd)
    for step in range(20):
        now = title(hwnd)
        if _api()[2].GetForegroundWindow() != hwnd or (step and now == first):
            return False
        if fits(now):
            keys(0x11, 0x57)  # Ctrl+W
            return True
        keys(0x11, 0x09)  # Ctrl+Tab
    return False


def type_text(text):
    """Печатает текст в активном окне, раскладка клавиатуры не важна."""
    import ctypes
    from ctypes import wintypes

    class Key(ctypes.Structure):
        _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]

    class Mouse(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("data", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]

    class Either(ctypes.Union):
        _fields_ = [("key", Key), ("mouse", Mouse)]

    class Input(ctypes.Structure):
        _fields_ = [("kind", wintypes.DWORD), ("data", Either)]

    send = ctypes.WinDLL("user32", use_last_error=True).SendInput
    send.argtypes = [wintypes.UINT, ctypes.POINTER(Input), ctypes.c_int]
    raw = text.encode("utf-16-le")
    for i in range(0, len(raw), 2):
        for flags in (4, 6):  # нажать и отпустить символ
            one = Input(1, Either(key=Key(0, int.from_bytes(raw[i:i + 2], "little"), flags, 0, 0)))
            send(1, ctypes.byref(one), ctypes.sizeof(Input))
        time.sleep(0.01)


def clipboard():
    """Скопированный текст или пустая строка."""
    import ctypes
    from ctypes import wintypes
    user, kernel = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    user.OpenClipboard.argtypes = [wintypes.HWND]
    user.GetClipboardData.argtypes, user.GetClipboardData.restype = [wintypes.UINT], ctypes.c_void_p
    kernel.GlobalLock.argtypes, kernel.GlobalLock.restype = [ctypes.c_void_p], ctypes.c_void_p
    kernel.GlobalUnlock.argtypes = [ctypes.c_void_p]
    for _ in range(5):
        if user.OpenClipboard(None):
            break
        time.sleep(0.1)  # буфер занят другой программой
    else:
        return ""
    try:
        handle = user.GetClipboardData(13)  # обычный текст
        place = kernel.GlobalLock(handle) if handle else None
        if not place:
            return ""
        try:
            return ctypes.wstring_at(place)
        finally:
            kernel.GlobalUnlock(handle)
    finally:
        user.CloseClipboard()


def click(x, y, pixels=False):
    """Щелчок мышкой. x и y: доли экрана от 0 до 1 или точки экрана."""
    user = _api()[2]
    if pixels:
        user.SetProcessDPIAware()
    else:
        x, y = x * user.GetSystemMetrics(0), y * user.GetSystemMetrics(1)
    user.SetCursorPos(int(x), int(y))
    time.sleep(0.1)
    user.mouse_event(2, 0, 0, 0, 0)
    user.mouse_event(4, 0, 0, 0, 0)


BUTTONS = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [Windows.Automation.AutomationElement]
$top = $A::FromHandle([IntPtr][long]$env:AZAMAT_HWND)
$ask = New-Object Windows.Automation.CacheRequest
$ask.Add($A::NameProperty); $ask.Add($A::BoundingRectangleProperty); $ask.Add($A::IsOffscreenProperty)
$on = $ask.Activate()
$all = $top.FindAll([Windows.Automation.TreeScope]::Descendants,
  (New-Object Windows.Automation.PropertyCondition($A::IsOffscreenProperty, $false)))
$on.Dispose()
foreach ($e in $all) {
  $r = $e.Cached.BoundingRectangle; $n = $e.Cached.Name
  if ($n -and $r.Width -gt 0 -and $r.Height -gt 0) {
    '{0}|{1}|{2}' -f [int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2), ($n -replace '[\r\n|]', ' ')
  }
}
"""


def buttons():
    """Подписанные кнопки и ссылки активного окна: [(x, y, подпись)]."""
    import subprocess
    hwnd = _api()[2].GetForegroundWindow()
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", BUTTONS], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=25, creationflags=0x08000000,
                             env=dict(os.environ, AZAMAT_HWND=str(hwnd))).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_buttons(out.decode("utf-8", "replace"))


def parse_buttons(text):
    found = []
    for line in text.lstrip("\ufeff").splitlines():
        part = line.strip().split("|", 2)
        if len(part) == 3 and part[2].strip():
            try:
                found.append((int(part[0]), int(part[1]), part[2].strip()))
            except ValueError:
                continue
    return found

def recycle(path):
    """Убирает файл или папку в корзину. True, если их больше нет на месте."""
    import ctypes
    from ctypes import wintypes

    class Operation(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("func", wintypes.UINT), ("source", ctypes.c_void_p), ("to", ctypes.c_void_p),
                    ("flags", ctypes.c_ushort), ("aborted", wintypes.BOOL), ("names", ctypes.c_void_p), ("title", ctypes.c_void_p)]
    text = ctypes.create_unicode_buffer(os.path.abspath(path) + "\0")  # список путей кончается двумя нулями
    # 0x40 в корзину, 0x10 без вопроса, 0x4 без окна, 0x400 без окон об ошибках, 0x4000 спросить, если в корзину не помещается
    job = Operation(None, 3, ctypes.cast(text, ctypes.c_void_p), None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000, False, None, None)
    code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(job))
    return code == 0 and not job.aborted and not os.path.exists(path)


def empty_bin():
    import ctypes
    return ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7) == 0


_grid = None


def grid(columns, rows):
    """Показать сетку с числами. grid(0, 0) убирает её."""
    global _grid
    import subprocess
    import sys
    if _grid and _grid.poll() is None:
        _grid.kill()
        _grid.wait()
        time.sleep(0.2)
    _grid = None
    if not columns:
        return True
    here = os.path.dirname(os.path.abspath(__file__))
    _grid = subprocess.Popen([sys.executable, os.path.join(here, "grid.py"), str(columns), str(rows)],
                             stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    time.sleep(1.2)
    return _grid.poll() is None
