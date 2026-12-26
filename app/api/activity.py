from fastapi import APIRouter, Request
from app.db import repository

router = APIRouter()


@router.get("/activity")
def activity(request: Request):
    runtime = request.app.state
    with runtime.lock:
        return repository.activity(runtime.db)
