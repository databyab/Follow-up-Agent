import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import config
from app.api import activity, invoices, reviews
from app.db import database
from app.services.worker import worker

STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app):
    if config.MODE == "live":
        config.validate()
    app.state.db = database.connect()
    app.state.health = "Starting"
    app.state.lock = threading.Lock()
    stop = threading.Event()
    task = threading.Thread(target=worker, args=(stop, app.state), daemon=True)
    task.start()
    try:
        yield
    finally:
        stop.set()
        task.join()
        app.state.db.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
app.mount("/static", StaticFiles(directory=STATIC), name="static")
for module in (invoices, reviews, activity):
    app.include_router(module.router)


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")
