"""Panel admina: tylko podgląd. Dostęp filtruje też Caddy, po adresie IP."""

import io
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from PIL import Image

from .. import prompts, storage, texts
from ..db import pool
from . import auth

COOKIE = "__Host-admin"
PAGE = 24
HERE = Path(__file__).parent
templates = Jinja2Templates(HERE / "templates")
templates.env.globals["NAMES"] = {
    "normal": "Zwykły",
    "funny": "Zabawny",
    "serious": "Poważny",
    "short": "Krótki",
    "medium": "Średni",
    "long": "Długi",
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if len(auth.KEY) < 32:
        raise RuntimeError("ADMIN_KEY musi mieć co najmniej 32 znaki")
    pool.open(wait=True)
    yield
    pool.close()


app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.middleware("http")
async def protect(request: Request, call_next):
    if (
        request.method == "POST"
        and request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        return Response(status_code=403)  # obca strona nie może np. zablokować logowania
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(401)
def to_login(*_):
    return RedirectResponse("/login", 303)


def require_admin(token: Annotated[str | None, Cookie(alias=COOKIE)] = None) -> str:
    with pool.connection() as c:
        admin = (
            token
            and c.execute(
                "SELECT login FROM admin_sessions JOIN admins a ON a.id = admin_id WHERE token_hash = %s AND expires_at > now()",
                [auth.token_hash(token)],
            ).fetchone()
        )
    if not admin:
        raise HTTPException(401)
    return admin["login"]


Admin = Annotated[str, Depends(require_admin)]


@app.get("/health")
def health():
    with pool.connection() as c:
        c.execute("SELECT 1")
    return {"status": "ok"}


@app.get("/style.css")
def style():
    return FileResponse(HERE / "style.css")


@app.get("/login")
def login_form(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
def log_in(
    request: Request,
    login: Annotated[str, Form(max_length=50)],
    password: Annotated[str, Form(max_length=200)],
    code: Annotated[str, Form(max_length=10)],
):
    with pool.connection() as c:
        token = auth.log_in(c, login, password, code.replace(" ", ""), request.client.host)
    if not token:
        return templates.TemplateResponse(request, "login.html", {"failed": True}, 401)
    response = RedirectResponse("/", 303)
    response.set_cookie(
        COOKIE,
        token,
        max_age=auth.SESSION_HOURS * 3600,
        secure=True,
        httponly=True,
        samesite="strict",
    )
    return response


@app.post("/logout")
def log_out(_: Admin, token: Annotated[str, Cookie(alias=COOKIE)]):
    with pool.connection() as c:
        c.execute("DELETE FROM admin_sessions WHERE token_hash = %s", [auth.token_hash(token)])
    response = RedirectResponse("/login", 303)
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")
    return response


@app.get("/")
def status(request: Request, admin: Admin):
    with pool.connection() as c:
        rows = c.execute(
            "SELECT style, length, count(*) AS total, count(*) FILTER (WHERE uses = 0) AS stock, max(created_at) AS newest "
            "FROM texts GROUP BY style, length"
        ).fetchall()
        counts = c.execute(
            "SELECT (SELECT count(*) FROM samples) AS samples, (SELECT count(*) FROM writers) AS writers"
        ).fetchone()
    found = {(r["style"], r["length"]): r for r in rows}
    stock = {
        style: [found.get((style, length)) for length in texts.LENGTHS]
        for style in prompts.VARIANTS
    }
    return templates.TemplateResponse(
        request,
        "status.html",
        {
            "admin": admin,
            "lengths": texts.LENGTHS,
            "stock": stock,
            "newest": max((r["newest"] for r in rows), default=None),
            "target": texts.STOCK,
            **counts,
        },
    )


@app.get("/samples")
def samples(request: Request, admin: Admin, page: Annotated[int, Query(ge=1, le=100_000)] = 1):
    with pool.connection() as c:
        rows = c.execute(
            "SELECT s.id, s.created_at, t.content FROM samples s "
            "JOIN texts t ON t.id = s.text_id ORDER BY s.created_at DESC, s.id LIMIT %s OFFSET %s",
            [PAGE + 1, (page - 1) * PAGE],
        ).fetchall()
    return templates.TemplateResponse(
        request,
        "samples.html",
        {"admin": admin, "samples": rows[:PAGE], "page": page, "more": len(rows) > PAGE},
    )


@app.get("/samples/{sample_id}")
def sample(
    request: Request,
    sample_id: UUID,
    admin: Admin,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
):
    with pool.connection() as c:
        found = c.execute(
            "SELECT s.*, t.content, t.style, t.length FROM samples s JOIN texts t ON t.id = s.text_id WHERE s.id = %s",
            [sample_id],
        ).fetchone()
    if not found:
        raise HTTPException(404)
    return templates.TemplateResponse(
        request, "sample.html", {"admin": admin, "sample": found, "page": page}
    )


@app.get("/photos/{sample_id}")
def photo(sample_id: UUID, _: Admin, small: bool = False):
    with pool.connection() as c:
        if not c.execute("SELECT 1 FROM samples WHERE id = %s", [sample_id]).fetchone():
            raise HTTPException(404)
    body = (
        storage.s3()
        .get_object(Bucket=storage.BUCKET, Key=storage.photo_key(sample_id))["Body"]
        .read()
    )
    return Response(shrink(body) if small else body, media_type="image/jpeg")


def shrink(photo: bytes) -> bytes:
    image = Image.open(io.BytesIO(photo))
    image.draft("RGB", (640, 640))  # dekoduje od razu w mniejszej skali
    image.thumbnail((640, 640))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=75)
    return out.getvalue()
