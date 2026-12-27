from __future__ import annotations

import unittest
from pathlib import Path
from uuid import uuid4

from psm_app.security import generate_password, password_strength_label
from psm_app.storage import VaultLockedError, VaultStore


class VaultStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_root = Path(__file__).resolve().parent / "_tmp"
        self.temp_root.mkdir(exist_ok=True)
        self.db_path = self.temp_root / f"vault-{uuid4().hex}.db"
        self.store = VaultStore(self.db_path)

    def tearDown(self) -> None:
        self.store.close()
        if self.db_path.exists():
            self.db_path.unlink()

    def test_initialize_and_unlock(self) -> None:
        self.store.initialize("çokgüçlü-ana-parola")
        session = self.store.unlock("çokgüçlü-ana-parola")

        entry_id = session.add_entry("GitHub", "naki", "Sup3rSecret!", "Kişisel hesap")
        entry = session.get_entry(entry_id)

        self.assertEqual(entry.service, "GitHub")
        self.assertEqual(entry.username, "naki")
        self.assertEqual(entry.password, "Sup3rSecret!")
        self.assertEqual(entry.notes, "Kişisel hesap")

    def test_wrong_password_rejected(self) -> None:
        self.store.initialize("çokgüçlü-ana-parola")

        with self.assertRaises(VaultLockedError):
            self.store.unlock("yanlış-parola")

    def test_update_delete_and_search(self) -> None:
        self.store.initialize("çokgüçlü-ana-parola")
        session = self.store.unlock("çokgüçlü-ana-parola")

        entry_id = session.add_entry("Mail", "ben", "ilkparola", "iş hesabı")
        session.update_entry(entry_id, "Mail", "ben", "yeniparola", "güncellendi")

        results = session.list_entries("güncellendi")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].password, "yeniparola")

        session.delete_entry(entry_id)
        self.assertEqual(session.list_entries(), [])


class SecurityHelpersTests(unittest.TestCase):
    def test_generate_password_respects_length(self) -> None:
        password = generate_password(24)
        self.assertEqual(len(password), 24)

    def test_password_strength_label(self) -> None:
        self.assertEqual(password_strength_label("12345678"), "Zayıf")
        self.assertIn(password_strength_label("Abcd1234!xyz"), {"Güçlü", "Çok güçlü"})


if __name__ == "__main__":
    unittest.main()
