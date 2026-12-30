import hashlib
import logging
import secrets
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid7

import psycopg
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import JSONResponse
from psycopg_pool import PoolTimeout
from pydantic import BaseModel

from . import limits, photos, storage, texts
from .db import pool

log = logging.getLogger("uvicorn.error")

COOKIE = "__Host-writer"
LANGUAGE = "pl-PL"
POLICY = (Path(__file__).parent / "policy.txt").read_text()
POLICY_VERSION = "0.2"  # zmień przy każdej zmianie treści; 1.0 po zatwierdzeniu


def register_policy() -> None:
    with pool.connection() as c:
        c.execute(
            "INSERT INTO consents VALUES (%s, %s) ON CONFLICT DO NOTHING", [POLICY_VERSION, POLICY]
        )
        saved = c.execute(
            "SELECT content FROM consents WHERE version = %s", [POLICY_VERSION]
        ).fetchone()
    if saved["content"] != POLICY:
        raise RuntimeError("Treść zasad się zmieniła: podnieś POLICY_VERSION")


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open(wait=True)
    register_policy()
    stop = threading.Event()
    threading.Thread(target=texts.keep_clean, args=[stop], daemon=True).start()
    if texts.URL:
        threading.Thread(target=texts.keep_stock, args=[stop], daemon=True).start()
    yield
    stop.set()
    pool.close()


app = FastAPI(title="Write For Bielik", version="1", lifespan=lifespan)
app.add_middleware(limits.UploadGate, path="/v1/sample/pair")
api = APIRouter(prefix="/v1")


@app.exception_handler(BotoCoreError)
@app.exception_handler(ClientError)
@app.exception_handler(PoolTimeout)
@app.exception_handler(psycopg.OperationalError)
def unavailable(_: Request, error: Exception):
    log.error("Magazyn danych: %s", error)
    return JSONResponse({"detail": "storage_unavailable"}, 503)


class SampleId(BaseModel):
    sample_id: UUID


class SampleText(SampleId):
    language: str
    word_count: int
    generated_text: str
    policy_version: str


class SendRequest(SampleId):
    policy_version: str
    policy_accepted: Literal[True]
    adult: Literal[True]


class Policy(BaseModel):
    policy_version: str
    text: str


class Progress(BaseModel):
    samples: int
    mine: int


def is_sent(c, sample_id: UUID) -> bool:
    return bool(c.execute("SELECT 1 FROM samples WHERE id = %s", [sample_id]).fetchone())


WriterToken = Annotated[str | None, Cookie(alias=COOKIE, include_in_schema=False)]


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def find_or_create_writer(c, token: str | None, response: Response) -> UUID:
    """Ciasteczko łączy próbki jednej osoby; w bazie jest tylko jego skrót."""
    if token and (
        writer := c.execute(
            "SELECT id FROM writers WHERE token_hash = %s", [token_hash(token)]
        ).fetchone()
    ):
        return writer["id"]
    token = secrets.token_urlsafe(32)
    response.set_cookie(
        COOKIE, token, max_age=400 * 86400, secure=True, httponly=True, samesite="strict"
    )
    return c.execute(
        "INSERT INTO writers (token_hash) VALUES (%s) RETURNING id", [token_hash(token)]
    ).fetchone()["id"]


@api.get("/health", include_in_schema=False)
def health():
    with pool.connection() as c:
        c.execute("SELECT 1")
    return {"status": "ok"}


@api.get("/policy")
def get_policy() -> Policy:
    """Zasady wykorzystania danych, które uczestnik akceptuje przed wysłaniem."""
    return Policy(policy_version=POLICY_VERSION, text=POLICY)


@api.get("/progress")
def get_progress(token: WriterToken = None) -> Progress:
    """Liczba zebranych próbek: wszystkich i wysłanych z tej przeglądarki (według ciasteczka)."""
    with pool.connection() as c:
        return Progress(
            **c.execute(
                "SELECT count(*) AS samples, count(*) FILTER (WHERE writer_id = "
                "(SELECT id FROM writers WHERE token_hash = %s)) AS mine FROM samples",
                [token_hash(token or "")],
            ).fetchone()
        )


@api.get("/sample/id")
def get_sample_id(response: Response) -> SampleId:
    """Nadaje próbce unikalny numer (UUIDv7)."""
    response.headers["Cache-Control"] = "no-store"
    return SampleId(sample_id=uuid7())


TOO_MANY = {429: {"description": "Za dużo żądań z jednego adresu w ciągu godziny"}}


@api.get(
    "/sample/text",
    dependencies=[Depends(limits.text_limit)],
    responses=TOO_MANY
    | {409: {"description": "Próbka już wysłana"}, 503: {"description": "Brak tekstów"}},
)
def get_sample_text(
    response: Response,
    sample_id: UUID | None = None,
    length: Literal["short", "medium", "long"] = "medium",
    style: Literal["normal", "funny", "serious"] = "normal",
) -> SampleText:
    """Zwraca tekst do przepisania. Ponowne wywołanie daje inny tekst i usuwa dołączone zdjęcie."""
    response.headers["Cache-Control"] = "no-store"
    sample_id = sample_id or uuid7()
    with pool.connection() as c:
        if is_sent(c, sample_id):
            raise HTTPException(409, "already_sent")
        text = texts.offer(c, style, length, sample_id) or texts.offer(c, style, length)
        if not text:
            raise HTTPException(503, "no_texts")
        c.execute(
            "INSERT INTO drafts (id, text_id) VALUES (%s, %s) "
            "ON CONFLICT (id) DO UPDATE SET text_id = excluded.text_id, photo = NULL",
            [sample_id, text["id"]],
        )
    return SampleText(
        sample_id=sample_id,
        language=LANGUAGE,
        word_count=texts.count_words(text["content"]),
        generated_text=text["content"],
        policy_version=POLICY_VERSION,
    )


@api.post(
    "/sample/pair",
    dependencies=[Depends(limits.require_free_disk)],
    responses=TOO_MANY
    | {
        404: {"description": "Nieznana próbka"},
        410: {"description": "Próbka ma już inny tekst"},
        413: {"description": "Ponad 8 MB"},
        422: {"description": "To nie jest poprawny JPEG"},
    },
)
def pair_sample(
    sample_id: Annotated[UUID, Form()],
    photo: UploadFile,
    generated_text: Annotated[str | None, Form(max_length=2000)] = None,
) -> SampleId:
    """Łączy tekst ze zdjęciem (JPEG). Ponowne wywołanie zastępuje zdjęcie.

    Opcjonalny `generated_text` to tekst pokazany uczestnikowi: gdy próbka ma już inny, zdjęcie jest odrzucane.
    """
    if photo.size > photos.MAX_BYTES:
        raise HTTPException(413, "photo_too_large")
    try:
        data, width, height = photos.normalize(photo.file)
    except photos.InvalidPhoto:
        raise HTTPException(422, "invalid_photo") from None
    with pool.connection() as c:
        # najpierw blokada, potem tekst: jedno zapytanie z JOIN nie widzi zmiany, na którą czekało
        c.execute("SELECT 1 FROM drafts WHERE id = %s FOR UPDATE", [sample_id])
        text = c.execute(
            "SELECT content FROM texts WHERE id = (SELECT text_id FROM drafts WHERE id = %s)",
            [sample_id],
        ).fetchone()
        if (
            text
            and generated_text is not None
            and text["content"].split() != generated_text.split()
        ):
            raise HTTPException(410, "text_replaced")
        paired = c.execute(
            "UPDATE drafts SET photo = %s, width = %s, height = %s, paired_at = now() WHERE id = %s",
            [data, width, height, sample_id],
        ).rowcount
        if not paired and not is_sent(c, sample_id):
            raise HTTPException(404, "unknown_sample")
    return SampleId(sample_id=sample_id)


@api.post(
    "/sample/send",
    responses={
        404: {"description": "Nieznana próbka"},
        409: {"description": "Brak zdjęcia albo nieaktualne zasady"},
    },
)
def send_sample(request: SendRequest, response: Response, token: WriterToken = None) -> SampleId:
    """Wysyła gotową parę do S3. Ponowne wywołanie nie tworzy duplikatu."""
    sample_id = request.sample_id
    with pool.connection() as c:
        c.execute("SELECT 1 FROM drafts WHERE id = %s FOR UPDATE", [sample_id])
        draft = c.execute(
            "SELECT d.*, t.content, t.style, t.model, t.prompt FROM drafts d JOIN texts t ON t.id = d.text_id "
            "WHERE d.id = %s",
            [sample_id],
        ).fetchone()
        if not draft:
            if is_sent(c, sample_id):
                return SampleId(sample_id=sample_id)
            raise HTTPException(404, "unknown_sample")
        if request.policy_version != POLICY_VERSION:
            raise HTTPException(409, "policy_changed")
        if not draft["photo"]:
            raise HTTPException(409, "photo_missing")
        writer_id = find_or_create_writer(c, token, response)
        size = {"width": draft["width"], "height": draft["height"]}
        sample = c.execute(
            "INSERT INTO samples (id, writer_id, text_id, consent_version, width, height, bytes) "
            "VALUES (%(id)s, %(writer)s, %(text)s, %(policy)s, %(width)s, %(height)s, %(bytes)s) RETURNING created_at",
            {
                "id": sample_id,
                "writer": writer_id,
                "text": draft["text_id"],
                "policy": POLICY_VERSION,
                "bytes": len(draft["photo"]),
            }
            | size,
        ).fetchone()
        c.execute("UPDATE texts SET uses = uses + 1 WHERE id = %s", [draft["text_id"]])
        c.execute("DELETE FROM drafts WHERE id = %s", [sample_id])
        storage.store(  # błąd zapisu cofa transakcję
            draft["photo"],
            {
                "sample_id": sample_id,
                "language": LANGUAGE,
                "word_count": texts.count_words(draft["content"]),
                "generated_text": draft["content"],
                "style": draft["style"],
                "policy_version": POLICY_VERSION,
                "writer_id": writer_id,
                "created_at": sample["created_at"],
                "model": draft["model"],
                "prompt": draft["prompt"],
            }
            | size,
        )
    return SampleId(sample_id=sample_id)


app.include_router(api)
