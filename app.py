from fastapi import FastAPI

app = FastAPI(title="PDF Report Generator API", version="0.1.0")


@app.get("/health")
def health():
    """Basic health check used by the setup checkpoint."""
    return {"status": "ok"}
