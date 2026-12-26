import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app import config
from app.db import repository
from app.email.sender import send
from app.services import workflow, scheduler

router = APIRouter()


class Command(BaseModel):
    id: str
    version: int
    action: str
    text: str = Field(default="",max_length=6000)


@router.post("/action")
def act(c: Command, request: Request):
    if request.headers.get("x-local-ui")!="1":
        raise HTTPException(403)
    runtime = request.app.state
    db = runtime.db
    with runtime.lock, db:
        try:
            if config.MODE=="demo" and c.action in ("Advance","Tomorrow"):
                repository.advance(db, config.DAY if c.action=="Advance" else 86400)
            elif config.MODE=="demo" and c.action=="Reply" and c.text.strip():
                if repository.get(db,c.id)["state"]=="Ready":
                    raise ValueError("Start this invoice first")
                workflow.receive(db,c.id,str(uuid.uuid4()),c.text.strip())
            else:
                workflow.action(db,c.id,c.action,c.version,c.text)
            if config.MODE=="demo":
                scheduler.tick(db,send)
        except ValueError as exc:
            raise HTTPException(409,str(exc))
    return {"ok":True}
