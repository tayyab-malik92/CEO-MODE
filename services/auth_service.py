"""Lightweight authentication: bcrypt hashes in SQLite, validated input."""
from __future__ import annotations

import re
import sqlite3
from typing import Optional

import bcrypt

from database import repository as repo

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


class AuthError(ValueError):
    pass


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except ValueError:
        return False


def signup(username: str, display_name: str, password: str, confirm: str) -> int:
    username = (username or "").strip()
    display_name = (display_name or "").strip()
    if not USERNAME_RE.match(username):
        raise AuthError("Username must be 3-32 characters: letters, numbers, dot, dash or underscore.")
    if username.lower() == "demo_ceo":
        raise AuthError("That username is reserved.")
    if not 1 <= len(display_name) <= 60:
        raise AuthError("Please enter your name (up to 60 characters).")
    if len(password) < 8:
        raise AuthError("Password must be at least 8 characters.")
    if password != confirm:
        raise AuthError("Passwords do not match.")
    try:
        return repo.create_user(username, display_name, hash_password(password))
    except sqlite3.IntegrityError as exc:
        raise AuthError("That username is already taken.") from exc


def login(username: str, password: str) -> int:
    user: Optional[sqlite3.Row] = repo.get_user_by_username((username or "").strip())
    if user is None or user["is_demo"] or not verify_password(password or "", user["password_hash"]):
        raise AuthError("Invalid username or password.")
    return int(user["id"])
