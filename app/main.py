from fastapi import FastAPI

app = FastAPI(title="Write for Bielik API")


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Write for Bielik backend działa!"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
