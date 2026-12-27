from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import string
from random import SystemRandom

from cryptography.fernet import Fernet

HASH_ITERATIONS = 600_000
KEY_ITERATIONS = 600_000
SALT_SIZE = 16
DEFAULT_PASSWORD_LENGTH = 18


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii")


def _b64decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data.encode("ascii"))


def generate_salt(size: int = SALT_SIZE) -> str:
    return _b64encode(os.urandom(size))


def _pbkdf2(password: str, salt: bytes, iterations: int, length: int = 32) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=length,
    )


def hash_master_password(password: str, salt_b64: str, iterations: int = HASH_ITERATIONS) -> str:
    return _b64encode(_pbkdf2(password, _b64decode(salt_b64), iterations))


def verify_master_password(
    password: str,
    *,
    salt_b64: str,
    expected_hash: str,
    iterations: int = HASH_ITERATIONS,
) -> bool:
    calculated = hash_master_password(password, salt_b64, iterations)
    return hmac.compare_digest(calculated, expected_hash)


def derive_fernet(password: str, salt_b64: str, iterations: int = KEY_ITERATIONS) -> Fernet:
    key = _b64encode(_pbkdf2(password, _b64decode(salt_b64), iterations))
    return Fernet(key.encode("ascii"))


def password_strength_label(password: str) -> str:
    score = 0
    if len(password) >= 12:
        score += 1
    if len(password) >= 16:
        score += 1
    if any(character.islower() for character in password):
        score += 1
    if any(character.isupper() for character in password):
        score += 1
    if any(character.isdigit() for character in password):
        score += 1
    if any(character in string.punctuation for character in password):
        score += 1

    if score <= 2:
        return "Zayıf"
    if score <= 4:
        return "Orta"
    if score == 5:
        return "Güçlü"
    return "Çok güçlü"


def generate_password(
    length: int = DEFAULT_PASSWORD_LENGTH,
    *,
    use_lower: bool = True,
    use_upper: bool = True,
    use_digits: bool = True,
    use_symbols: bool = True,
) -> str:
    if length < 8:
        raise ValueError("Parola uzunluğu en az 8 olmalı.")

    pools: list[str] = []
    if use_lower:
        pools.append(string.ascii_lowercase)
    if use_upper:
        pools.append(string.ascii_uppercase)
    if use_digits:
        pools.append(string.digits)
    if use_symbols:
        pools.append("!@#$%^&*()-_=+[]{};:,.?/|")

    if not pools:
        raise ValueError("En az bir karakter grubu seçilmelidir.")

    password_chars = [secrets.choice(pool) for pool in pools]
    all_characters = "".join(pools)
    password_chars.extend(secrets.choice(all_characters) for _ in range(length - len(password_chars)))

    randomizer = SystemRandom()
    randomizer.shuffle(password_chars)
    return "".join(password_chars)
