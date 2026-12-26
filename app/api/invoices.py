from fastapi import APIRouter, Request

from app import config
from app.db import repository
from app.services.workflow import ACTIONS

router = APIRouter()


@router.get("/state")
def state(request: Request):
    runtime = request.app.state
    with runtime.lock:
        db = runtime.db
        return dict(
            mode=config.MODE, engine=config.ENGINE, health=runtime.health,
            now=repository.now(db), day=config.DAY, actions=ACTIONS,
            recipient=config.DEST if config.MODE == "live" else "",
            samples=config.CASES if config.MODE == "demo" else [],
            rows=repository.invoices(db), events=repository.activity(db)
        )
