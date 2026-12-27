from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cryptography.fernet import InvalidToken

from psm_app.security import (
    HASH_ITERATIONS,
    KEY_ITERATIONS,
    derive_fernet,
    generate_salt,
    hash_master_password,
    verify_master_password,
)


class VaultError(Exception):
    """Base exception for vault operations."""


class VaultLockedError(VaultError):
    """Raised when the vault cannot be unlocked."""


@dataclass(slots=True)
class VaultEntry:
    entry_id: int
    service: str
    username: str
    password: str
    notes: str
    created_at: str
    updated_at: str


def default_vault_path() -> Path:
    appdata = os.getenv("LOCALAPPDATA")
    if appdata:
        base_dir = Path(appdata)
    else:
        base_dir = Path.home() / ".local" / "share"
    target = base_dir / "PSM"
    target.mkdir(parents=True, exist_ok=True)
    return target / "vault.db"


class VaultStore:
    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = Path(db_path) if db_path else default_vault_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self._ensure_schema()

    def close(self) -> None:
        self.connection.close()

    def is_initialized(self) -> bool:
        return self._get_metadata("master_hash") is not None

    def initialize(self, master_password: str) -> None:
        if self.is_initialized():
            raise VaultError("Kasa zaten kurulmuş.")
        if len(master_password) < 10:
            raise VaultError("Ana parola en az 10 karakter olmalıdır.")

        master_salt = generate_salt()
        encryption_salt = generate_salt()
        metadata = {
            "schema_version": "1",
            "hash_iterations": str(HASH_ITERATIONS),
            "key_iterations": str(KEY_ITERATIONS),
            "master_salt": master_salt,
            "master_hash": hash_master_password(master_password, master_salt, HASH_ITERATIONS),
            "encryption_salt": encryption_salt,
        }

        with self.connection:
            for key, value in metadata.items():
                self.connection.execute(
                    """
                    INSERT INTO metadata (key, value)
                    VALUES (?, ?)
                    """,
                    (key, value),
                )

    def unlock(self, master_password: str) -> "VaultSession":
        if not self.is_initialized():
            raise VaultError("Kasa kurulmamış.")

        hash_iterations = int(self._require_metadata("hash_iterations"))
        key_iterations = int(self._require_metadata("key_iterations"))
        master_salt = self._require_metadata("master_salt")
        master_hash = self._require_metadata("master_hash")
        encryption_salt = self._require_metadata("encryption_salt")

        if not verify_master_password(
            master_password,
            salt_b64=master_salt,
            expected_hash=master_hash,
            iterations=hash_iterations,
        ):
            raise VaultLockedError("Ana parola yanlış.")

        return VaultSession(
            connection=self.connection,
            fernet=derive_fernet(master_password, encryption_salt, key_iterations),
        )

    def _ensure_schema(self) -> None:
        with self.connection:
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_enc TEXT NOT NULL,
                    username_enc TEXT NOT NULL,
                    password_enc TEXT NOT NULL,
                    notes_enc TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _get_metadata(self, key: str) -> str | None:
        result = self.connection.execute(
            "SELECT value FROM metadata WHERE key = ?",
            (key,),
        ).fetchone()
        return None if result is None else str(result["value"])

    def _require_metadata(self, key: str) -> str:
        value = self._get_metadata(key)
        if value is None:
            raise VaultError(f"Eksik metadata: {key}")
        return value


class VaultSession:
    def __init__(self, *, connection: sqlite3.Connection, fernet) -> None:
        self.connection = connection
        self.fernet = fernet

    def list_entries(self, query: str = "") -> list[VaultEntry]:
        rows = self.connection.execute(
            """
            SELECT id, service_enc, username_enc, password_enc, notes_enc, created_at, updated_at
            FROM entries
            ORDER BY updated_at DESC
            """
        ).fetchall()

        results: list[VaultEntry] = []
        normalized_query = query.strip().lower()
        for row in rows:
            entry = self._decrypt_row(row)
            if normalized_query and normalized_query not in self._entry_search_text(entry):
                continue
            results.append(entry)
        return results

    def get_entry(self, entry_id: int) -> VaultEntry:
        row = self.connection.execute(
            """
            SELECT id, service_enc, username_enc, password_enc, notes_enc, created_at, updated_at
            FROM entries
            WHERE id = ?
            """,
            (entry_id,),
        ).fetchone()
        if row is None:
            raise VaultError("Kayıt bulunamadı.")
        return self._decrypt_row(row)

    def add_entry(self, service: str, username: str, password: str, notes: str = "") -> int:
        self._validate_entry(service, username, password)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        encrypted = self._encrypt_fields(service, username, password, notes)
        with self.connection:
            cursor = self.connection.execute(
                """
                INSERT INTO entries (
                    service_enc,
                    username_enc,
                    password_enc,
                    notes_enc,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (*encrypted, now, now),
            )
        return int(cursor.lastrowid)

    def update_entry(self, entry_id: int, service: str, username: str, password: str, notes: str = "") -> None:
        self._validate_entry(service, username, password)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        encrypted = self._encrypt_fields(service, username, password, notes)
        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE entries
                SET service_enc = ?, username_enc = ?, password_enc = ?, notes_enc = ?, updated_at = ?
                WHERE id = ?
                """,
                (*encrypted, now, entry_id),
            )
        if cursor.rowcount == 0:
            raise VaultError("Güncellenecek kayıt bulunamadı.")

    def delete_entry(self, entry_id: int) -> None:
        with self.connection:
            cursor = self.connection.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        if cursor.rowcount == 0:
            raise VaultError("Silinecek kayıt bulunamadı.")

    def _entry_search_text(self, entry: VaultEntry) -> str:
        return " ".join((entry.service, entry.username, entry.notes)).lower()

    def _decrypt_row(self, row: sqlite3.Row) -> VaultEntry:
        try:
            return VaultEntry(
                entry_id=int(row["id"]),
                service=self._decrypt(row["service_enc"]),
                username=self._decrypt(row["username_enc"]),
                password=self._decrypt(row["password_enc"]),
                notes=self._decrypt(row["notes_enc"]),
                created_at=str(row["created_at"]),
                updated_at=str(row["updated_at"]),
            )
        except InvalidToken as exc:
            raise VaultLockedError("Kasa verileri çözülemedi.") from exc

    def _validate_entry(self, service: str, username: str, password: str) -> None:
        if not service.strip():
            raise VaultError("Servis adı boş bırakılamaz.")
        if not username.strip():
            raise VaultError("Kullanıcı adı boş bırakılamaz.")
        if not password.strip():
            raise VaultError("Parola boş bırakılamaz.")

    def _encrypt_fields(self, service: str, username: str, password: str, notes: str) -> tuple[str, str, str, str]:
        return (
            self._encrypt(service.strip()),
            self._encrypt(username.strip()),
            self._encrypt(password),
            self._encrypt(notes.strip()),
        )

    def _encrypt(self, value: str) -> str:
        return self.fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def _decrypt(self, value: str) -> str:
        return self.fernet.decrypt(value.encode("utf-8")).decode("utf-8")
