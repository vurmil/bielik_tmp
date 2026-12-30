"""Ochrona przed zalaniem dysku. Liczniki są w pamięci, bo backend to jeden proces."""

import shutil
import time
from collections import Counter

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

MIN_FREE_BYTES = 5 * 10**9


class HourlyLimit:
    """Liczba żądań na godzinę z jednego adresu IP."""

    def __init__(self, limit: int):
        self.limit = limit
        self.hour = 0
        self.hits: Counter[str] = Counter()

    def __call__(self, request: Request) -> None:
        if not self.allows(request.client.host):
            raise HTTPException(429, "too_many_requests")

    def allows(self, address: str) -> bool:
        hour = int(time.time() // 3600)
        if hour != self.hour:
            self.hour, self.hits = hour, Counter()
        self.hits[address] += 1
        return self.hits[address] <= self.limit


# z zapasem na klasę lub biuro za jednym adresem
text_limit = HourlyLimit(1000)
photo_limit = HourlyLimit(300)


class UploadGate:
    """Limity wysyłki zdjęć działają przed odebraniem treści, inaczej niedokończone wysyłki zajęłyby miejsce wszystkim."""

    MAX_ACTIVE = 20  # naraz z jednego adresu

    def __init__(self, app, path: str):
        self.app, self.path = app, path
        self.active: Counter[str] = Counter()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] != self.path:
            return await self.app(scope, receive, send)
        address = scope["client"][0]
        if self.active[address] >= self.MAX_ACTIVE:
            return await JSONResponse({"detail": "too_many_uploads"}, 503)(scope, receive, send)
        if not photo_limit.allows(address):
            return await JSONResponse({"detail": "too_many_requests"}, 429)(scope, receive, send)
        self.active[address] += 1
        try:
            await self.app(scope, receive, send)
        finally:
            self.active[address] -= 1
            if not self.active[address]:
                del self.active[address]


def require_free_disk() -> None:
    if shutil.disk_usage("/").free < MIN_FREE_BYTES:
        raise HTTPException(503, "disk_full")
