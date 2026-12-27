"""Windows clipboard with a sequence token for each explicit copy."""
import ctypes as c
import sys


class WindowsClipboard:
    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.api = c.windll.user32
        self.kernel = c.windll.kernel32
        self.kernel.GlobalAlloc.restype = c.c_void_p
        self.kernel.GlobalLock.restype = c.c_void_p
        self.api.SetClipboardData.restype = c.c_void_p
        self.api.GetClipboardOwner.restype = c.c_void_p

    def put(self, value):
        raw = (value + "\0").encode("utf-16-le")
        if not self.api.OpenClipboard(c.c_void_p(self.hwnd)):
            return None
        handle = None
        try:
            handle = c.c_void_p(self.kernel.GlobalAlloc(2, c.c_size_t(len(raw))))
            if not handle:
                return None
            ptr = self.kernel.GlobalLock(handle)
            if not ptr:
                return None
            c.memmove(ptr, raw, len(raw))
            self.kernel.GlobalUnlock(handle)
            if not self.api.EmptyClipboard() or not self.api.SetClipboardData(13, handle):
                return None
            handle = None  # Ownership passed to Windows.
            return self.api.GetClipboardSequenceNumber() or None
        finally:
            if handle:
                self.kernel.GlobalFree(handle)
            self.api.CloseClipboard()

    def clear_if_owned(self, token):
        if not self.api.OpenClipboard(c.c_void_p(self.hwnd)):
            return False
        try:
            if (self.api.GetClipboardOwner() == self.hwnd
                    and self.api.GetClipboardSequenceNumber() == token):
                return bool(self.api.EmptyClipboard())
            return True
        finally:
            self.api.CloseClipboard()


class TemporaryCopy:
    def __init__(self, root, backend=None):
        self.root = root
        self.backend = backend
        if backend is None and sys.platform == "win32":
            self.backend = WindowsClipboard(root.winfo_id())
        self.token = self.timer = None

    def copy(self, value):
        token = self.backend.put(value) if self.backend else None
        if token is None:
            return False
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.token = token
        self.timer = self.root.after(20_000, self.clear)
        return True

    def clear(self, retries=5):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.token is not None:
            if not self.backend.clear_if_owned(self.token) and retries:
                self.timer = self.root.after(200, self.clear, retries - 1)
            else:
                self.token = None
