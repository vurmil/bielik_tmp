"""Logowanie do panelu: hasło, TOTP (RFC 6238), sesje i rejestr logowań."""

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time

KEY = os.environ.get("ADMIN_KEY", "").encode()
STEP = 30
SESSION_HOURS = 8
MAX_FAILURES = 5  # w ciągu 15 minut, dla konta lub adresu


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=2**26)


def totp_secret(salt: bytes) -> bytes:
    """Sekret powstaje z klucza kontenera i soli, więc sama baza go nie zdradza."""
    return hmac.digest(KEY, salt, "sha256")[:20]


def totp_code(salt: bytes, step: int) -> str:
    digest = hmac.digest(totp_secret(salt), struct.pack(">Q", step), "sha1")
    offset = digest[-1] & 15
    return f"{(struct.unpack('>I', digest[offset : offset + 4])[0] & 0x7FFFFFFF) % 10**6:06}"


def totp_uri(login: str, salt: bytes) -> str:
    return f"otpauth://totp/Write%20For%20Bielik:{login}?secret={base64.b32encode(totp_secret(salt)).decode()}&issuer=Write%20For%20Bielik"


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def log_in(c, login: str, password: str, code: str, ip: str) -> str | None:
    """Zwraca token sesji albo None. Odpowiedź nie zdradza, co było błędne."""
    c.execute("SELECT pg_advisory_xact_lock(3)")  # równoległe próby nie ominą blokady
    admin = c.execute("SELECT * FROM admins WHERE login = %s", [login]).fetchone()
    known = login if admin else None  # ktoś mógł wpisać hasło w pole loginu
    failures = c.execute(
        "SELECT count(*) AS n FROM admin_logins WHERE result = 'failed' AND created_at > now() - interval '15 minutes' "
        "AND (login = %s OR ip = %s)",
        [known, ip],
    ).fetchone()["n"]
    result, token = "locked", None
    if failures < MAX_FAILURES:
        result = "ok" if check(c, admin, password, code) else "failed"
    if result == "ok":
        token = secrets.token_urlsafe(32)
        c.execute("DELETE FROM admin_sessions WHERE expires_at < now()")
        c.execute(
            "INSERT INTO admin_sessions VALUES (%s, %s, now() + make_interval(hours => %s))",
            [token_hash(token), admin["id"], SESSION_HOURS],
        )
    c.execute(
        "INSERT INTO admin_logins (login, ip, result) VALUES (%s, %s, %s)", [known, ip, result]
    )
    return token


def check(c, admin: dict | None, password: str, code: str) -> bool:
    salt = admin["password_salt"] if admin else bytes(16)
    password_ok = hmac.compare_digest(
        hash_password(password, salt), admin["password_hash"] if admin else bytes(64)
    )
    if not (admin and password_ok):
        return False
    now = int(time.time()) // STEP
    for step in (now - 1, now, now + 1):
        if hmac.compare_digest(totp_code(admin["totp_salt"], step).encode(), code.encode()):
            # kod działa tylko raz
            return bool(
                c.execute(
                    "UPDATE admins SET totp_step = %s WHERE id = %s AND totp_step < %s",
                    [step, admin["id"], step],
                ).rowcount
            )
    return False
