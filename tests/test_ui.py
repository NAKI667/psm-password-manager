"""Only generated data, in-memory databases and a simulated Windows clipboard."""
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from psm_app.clipboard import TemporaryCopy, WindowsClipboard
from psm_app.ui import PasswordManagerApp, IDLE_SECONDS


def walk(parent):
    for child in parent.winfo_children():
        yield child
        yield from walk(child)


class DemoTests(unittest.TestCase):
    def setUp(self):
        guard = patch("psm_app.storage.default_vault_path", side_effect=AssertionError("local access"))
        guard.start()
        self.addCleanup(guard.stop)
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = PasswordManagerApp(self.root, demo_only=True)
        self.addCleanup(self.app.destroy)

    def click(self, text):
        next(w for w in walk(self.root) if isinstance(w, tk.Button) and w["text"] == text).invoke()

    def expire(self):
        self.root.after_cancel(self.app.timer)
        with patch("psm_app.ui.time.monotonic", return_value=self.app.deadline + 1):
            self.app.tick()
        self.assertIsNone(self.app.session)
        self.assertIsNone(self.app.store)
        self.assertIsNone(self.app.search)
        self.assertEqual(self.app.page, "start")

    def test_demo_dark_in_both_languages(self):
        for page in ("vault", "palette", "generator"):
            self.app.go(page)
            for language in ("EN", "TR"):
                self.click(language)
                self.assertEqual(self.root["bg"], "#080809")
                for widget in walk(self.root):
                    if isinstance(widget, tk.Button):
                        self.assertNotIn(widget["text"], ("Light", "Dark", "Açık", "Koyu"))
                    if isinstance(widget, (tk.Entry, tk.Text, tk.Frame, tk.Label, tk.Canvas)):
                        self.assertIn(widget["bg"], ("#080809", "#111113", "#1b1b20", "#35343d"))

    def test_regular_start_dark_without_local_access(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = PasswordManagerApp(self.root)
        self.addCleanup(self.app.destroy)
        self.assertIsNone(self.app.store)
        self.assertEqual(self.root["bg"], "#080809")
        self.click("EN")
        self.assertEqual(self.root["bg"], "#080809")

    def test_demo_is_in_memory_and_resets(self):
        a = self.app
        self.assertEqual(a.store.connection.execute("PRAGMA database_list").fetchone()[2], "")
        a.session.delete_entry(a.selected)
        a.lock()
        self.click("Demoyu başlat")
        self.assertEqual(len(a.session.list_entries()), 5)

    def test_idle_closes_search(self):
        self.app.quick()
        field = self.app.search
        field.insert(0, "Orbit")
        self.expire()
        self.assertFalse(field.winfo_exists())
        self.assertEqual(self.app.query, "")

    def test_idle_closes_visible_password_and_clears_own_copy(self):
        a = self.app
        a.clip.backend = Mock()
        a.clip.copy("synthetic")
        self.click("Göster")
        pw = next(w for w in walk(a.details) if isinstance(w, tk.Entry)
                  and w.get() == a.session.get_entry(a.selected).password)
        self.assertFalse(pw["show"])
        self.expire()
        self.assertFalse(pw.winfo_exists())
        a.clip.backend.clear_if_owned.assert_called_once()

    def test_activity_extends_timer(self):
        with patch("psm_app.ui.time.monotonic", return_value=100):
            self.app.activity()
        self.assertEqual(self.app.deadline, 100 + IDLE_SECONDS)

    def test_search_generator_and_editor(self):
        a = self.app
        a.search.insert(0, "vela")
        self.assertEqual(a.session.get_entry(a.selected).service, "Vela")
        self.click("EN")
        self.click("Generator")
        self.assertEqual(len(a.generated), a.length)
        value = a.generated
        self.click("Use in new entry")
        fields = [w for w in walk(a.body) if isinstance(w, tk.Entry)]
        self.assertEqual(fields[2].get(), value)
        fields[0].insert(0, "Synthetic")
        fields[1].insert(0, "demo")
        self.click("Save")
        self.assertEqual(len(a.session.list_entries()), 6)
        self.click("Delete")
        self.click("Delete")
        self.assertEqual(len(a.session.list_entries()), 5)


class ClipboardTests(unittest.TestCase):
    def test_owner_and_sequence_checked_while_open(self):
        backend = WindowsClipboard.__new__(WindowsClipboard)
        backend.hwnd = 42
        for owner, seq, expected in [(42, 12, 1), (42, 13, 0), (77, 12, 0), (77, 13, 0)]:
            api = backend.api = Mock()
            api.GetClipboardOwner.return_value = owner
            api.GetClipboardSequenceNumber.return_value = seq
            self.assertTrue(backend.clear_if_owned(12))
            self.assertEqual(api.EmptyClipboard.call_count, expected)
            api.CloseClipboard.assert_called_once()

    def test_new_copy_replaces_timer(self):
        root, backend = Mock(), Mock()
        backend.put.side_effect = [7, 8]
        temp = TemporaryCopy(root, backend)
        temp.copy("synthetic")
        temp.copy("synthetic")
        root.after_cancel.assert_called_once()
        root.after.assert_called_with(20_000, temp.clear)
        temp.clear()
        backend.clear_if_owned.assert_called_once_with(8)

