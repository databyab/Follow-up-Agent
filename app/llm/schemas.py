from typing import Literal
from pydantic import BaseModel, ConfigDict


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent: Literal["promise", "dispute", "claim", "other", "review"]
    reason: str
    day: str = ""
    amount: int = 0
