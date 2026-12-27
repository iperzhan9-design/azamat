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
