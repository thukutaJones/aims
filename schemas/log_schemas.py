# Pydantic Models
from typing import List,Optional
from pydantic import BaseModel

class LogSchema(BaseModel):
    user_id: str
    endpoint: str
    message: str
    created: str

class UpdateLogSchema(BaseModel):
    user_id: Optional[str]=None
    endpoint: Optional[str]=None
    message: Optional[str]=None
    created: Optional[str]=None
