"""Zapas tekstów od Bielika i ich przydzielanie."""

import logging
import os
import random
import re
import threading
from itertools import product
from uuid import UUID

import httpx

from . import prompts
from .db import pool

log = logging.getLogger("uvicorn.error")

URL = os.environ.get("BIELIK_URL", "")
MODEL = os.environ.get("BIELIK_MODEL", "")
STOCK = int(os.environ.get("TEXT_STOCK", "200"))

ALLOWED = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9 .,;:!?()%/'\"„”–—-]+")
CHATTER = re.compile(r"(oto|jasne|oczywiście|pewnie|tekst)\b[^.!?]*:", re.IGNORECASE)
LABEL = re.compile(
    r"\b(data|godzina|cena|puenta|żart|uwaga|temat|bohater|pora|pytanie|odpowiedź)\s*:|\)[.!?]*$",
    re.IGNORECASE,
)
BLOCKED = re.compile(  # żart modelu bywa obraźliwy mimo zakazu w poleceniu
    r"\b((wódk|wódecz|bimb(er|ru)|alkohol|pijan|kielisz|nalewk|papieros|narkoty|hitler|nazis|stalin|putin|faszy|komunis|komunizm"
    r"|żyd|cygan|murzyn|lesbij|kalek|debil|idiot|polityk|prezydent|minister|sejm|biskup|papież|jezus|modlit"
    r"|kurw|chuj|pierdol|pieprzon|gówn|seks|erot|samobój|zabi[ćłj]|morder)\w*"
    r"|pedał(y|ów)?|piw(o|a|em|ko|ka|kiem)|win(o|a|em|ko|ka)|gej(a|e|em|ów)?|premier(em|owi|zy)?|pose?ł(a|em|owie|ów)?"
    r"|ksi(ądz|ędz\w+)|b(óg|oga|ogu|ogiem)|dup(a|ą|ę|y|ie)|sra(ć|ł)|trup(a|em|y|ów)?)\b",
    re.IGNORECASE,
)
LENGTHS = {"short": (5, 14), "medium": (15, 40), "long": (41, 80)}  # zakres słów


def count_words(text: str) -> int:
    return sum(any(ch.isalnum() for ch in word) for word in text.split())


def clean(raw: str, length: str) -> str | None:
    """Zwraca tekst gotowy do przepisania albo None, gdy się nie nadaje."""
    text = re.sub(r"[ \t\u00a0]+", " ", raw.strip())
    if re.fullmatch(r"[„\"][^„”\"]*[”\"]", text):
        text = text[1:-1].strip()
    shortest, longest = LENGTHS[length]
    if not shortest <= count_words(text) <= longest or not ALLOWED.fullmatch(text):
        return None
    return None if CHATTER.match(text) or LABEL.search(text) or BLOCKED.search(text) else text


def next_prompt(c, style: str, length: str) -> str:
    """Losuje spośród wariantów, z których powstało najmniej tekstów."""
    rows = c.execute(
        "SELECT prompt, count(*) AS n FROM texts WHERE style = %s AND length = %s GROUP BY prompt",
        [style, length],
    )
    used = {r["prompt"]: r["n"] for r in rows}
    variants = prompts.VARIANTS[style]
    candidates = (
        prompts.BUILD[style](length, *variant) for variant in random.sample(variants, len(variants))
    )
    return min(candidates, key=lambda prompt: used.get(prompt, 0))


def generate(prompt: str, style: str, length: str) -> str | None:
    response = httpx.post(
        URL,
        json={
            "model": MODEL,
            "messages": prompts.messages(style, length, prompt),
            "stream": False,
            # po akapicie bywa już tylko komentarz modelu
            "options": {"temperature": 0.7, "num_predict": 400, "stop": ["\n"]},
        },
        timeout=120,
    )
    response.raise_for_status()
    return clean(response.json()["message"]["content"], length)


def refill() -> float:
    """Dokłada najwyżej jeden tekst tam, gdzie zapas jest najmniejszy. Zwraca liczbę sekund do następnej próby."""
    with pool.connection() as c:
        rows = c.execute(
            "SELECT style, length, count(*) AS n FROM texts WHERE uses = 0 GROUP BY style, length"
        )
        stock = dict.fromkeys(product(prompts.VARIANTS, LENGTHS), 0) | {
            (r["style"], r["length"]): r["n"] for r in rows
        }
        style, length = min(stock, key=lambda key: stock[key])
        if stock[style, length] >= STOCK:
            return 10
        prompt = next_prompt(c, style, length)
    text = generate(prompt, style, length)
    if text is None:
        return 1
    with pool.connection() as c:
        added = c.execute(
            "INSERT INTO texts (content, style, length, model, prompt) VALUES (%s, %s, %s, %s, %s) ON CONFLICT (content) DO NOTHING",
            [text, style, length, MODEL, prompt],
        ).rowcount
    return 0 if added else 1


def forget_drafts() -> None:
    """Usuwa niewysłane zdjęcia po dobie, a porzucone próbki po 30 dniach."""
    with pool.connection() as c:
        c.execute(
            "UPDATE drafts SET photo = NULL WHERE photo IS NOT NULL AND paired_at < now() - interval '1 day'"
        )
        c.execute("DELETE FROM drafts WHERE created_at < now() - interval '30 days'")


def keep_clean(stop: threading.Event) -> None:
    """Osobny wątek: awaria modelu nie może zatrzymać usuwania zdjęć."""
    while True:
        try:
            forget_drafts()
        except Exception as error:  # noqa: BLE001
            log.warning("Porządki: %s", type(error).__name__)
        if stop.wait(600):
            return


def keep_stock(stop: threading.Event) -> None:
    wait, failures = 0.0, 0
    while not stop.wait(wait):
        try:
            wait, failures = refill(), 0
        except Exception as error:  # noqa: BLE001 # wątek ma przetrwać każdą awarię modelu i bazy
            wait, failures = min(5 * 2**failures, 300), failures + 1
            status = getattr(getattr(error, "response", None), "status_code", "")
            log.warning("Bielik: %s %s, ponowienie za %s s", type(error).__name__, status, wait)


def offer(c, style: str, length: str, other_than: UUID | None = None) -> dict | None:
    """Wydaje tekst przepisany najmniej razy, a spośród nich najdawniej proponowany. Pomija obecny tekst podanej próbki."""
    c.execute("SELECT pg_advisory_xact_lock(2)")
    return c.execute(
        "UPDATE texts SET offered_at = clock_timestamp() WHERE id = "
        "(SELECT id FROM texts WHERE style = %s AND length = %s AND id IS DISTINCT FROM (SELECT text_id FROM drafts WHERE id = %s) "
        "ORDER BY uses, offered_at NULLS FIRST, id LIMIT 1) "
        "RETURNING id, content",
        [style, length, other_than],
    ).fetchone()
