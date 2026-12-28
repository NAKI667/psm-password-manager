"""Windows only. Capture the three synthetic demo views, never the desktop."""
import sys
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from psm_app.ui import PasswordManagerApp


def main():
    if sys.platform != "win32":
        raise SystemExit("Windows required.")
    from PIL import ImageGrab

    out = Path("build") / "demo"
    out.mkdir(parents=True, exist_ok=True)
    with patch("psm_app.storage.default_vault_path", side_effect=RuntimeError("Demo only")):
        root = tk.Tk()
        app = PasswordManagerApp(root, demo_only=True)
        try:
            app.selected = next(e.entry_id for e in app.session.list_entries() if e.service == "Orbit")
            for view in ("vault", "palette", "generator"):
                app.go(view)
                root.update()
                hwnd = root.winfo_id()
                if not hwnd or not app.demo:
                    raise RuntimeError("Demo window unavailable")
                image = ImageGrab.grab(window=hwnd)
                if not image.getbbox() or image.size != (root.winfo_width(), root.winfo_height()):
                    raise RuntimeError("Invalid demo capture")
                image.save(out / (view + ".png"))
        finally:
            app.destroy()


if __name__ == "__main__":
    main()
