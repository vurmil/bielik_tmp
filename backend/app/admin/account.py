"""Zakłada konto albo resetuje jego hasło i TOTP: docker compose run --rm admin-account LOGIN"""

import getpass
import re
import secrets
import sys

import segno

from ..db import pool
from . import auth


def save(c, login: str, password: str) -> bytes:
    password_salt, totp_salt = secrets.token_bytes(16), secrets.token_bytes(16)
    admin = c.execute(
        "INSERT INTO admins (login, password_salt, password_hash, totp_salt) VALUES (%s, %s, %s, %s) "
        "ON CONFLICT (login) DO UPDATE SET password_salt = excluded.password_salt, "
        "password_hash = excluded.password_hash, totp_salt = excluded.totp_salt, totp_step = 0 RETURNING id",
        [login, password_salt, auth.hash_password(password, password_salt), totp_salt],
    ).fetchone()
    c.execute("DELETE FROM admin_sessions WHERE admin_id = %s", [admin["id"]])
    return totp_salt


if __name__ == "__main__":
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-z0-9._-]{3,50}", sys.argv[1]):
        sys.exit("Podaj login: 3-50 znaków, małe litery, cyfry, kropka, myślnik.")
    if len(auth.KEY) < 32:
        sys.exit("Ustaw ADMIN_KEY w pliku .env.")
    password = getpass.getpass("Hasło (min. 12 znaków): ")
    if len(password) < 12 or password != getpass.getpass("Powtórz hasło: "):
        sys.exit("Hasło jest za krótkie albo się różni.")
    pool.open(wait=True)
    with pool.connection() as c:
        salt = save(c, sys.argv[1], password)
    pool.close()
    print("Zeskanuj kod w aplikacji TOTP (np. Google Authenticator):")
    segno.make(auth.totp_uri(sys.argv[1], salt)).terminal(compact=True)
