from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Write for Bielik API")

# Automatycznie zbiera czasy odpowiedzi, liczbę requestów i kody HTTP na /metrics
Instrumentator().instrument(app).expose(app)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Write for Bielik backend działa!"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
